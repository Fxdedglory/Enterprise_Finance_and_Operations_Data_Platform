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
    "description": "Control journals, AP matching, close tasks, cash application, and financial reporting.",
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
        "rowDescription": "Manual journal entry",
        "rowStatus": "Draft",
        "owner": "Controller",
        "fields": [
          {
            "name": "journalId",
            "label": "Journal ID",
            "type": "text",
            "default": "GL-AUTO",
            "required": true
          },
          {
            "name": "journalDate",
            "label": "Journal Date",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "ledgerAccount",
            "label": "Ledger Account",
            "type": "text",
            "default": "6100-Operations Expense",
            "required": true
          },
          {
            "name": "amount",
            "label": "Amount",
            "type": "number",
            "default": "84200",
            "required": true
          },
          {
            "name": "debitCredit",
            "label": "Debit/Credit",
            "type": "select",
            "default": "Debit",
            "required": true,
            "options": [
              "Debit",
              "Credit"
            ]
          },
          {
            "name": "description",
            "label": "Description",
            "type": "textarea",
            "default": "Accrual journal entry",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Controller Review",
            "required": true,
            "options": [
              "Draft",
              "Controller Review",
              "Ready to Post",
              "Posted"
            ]
          },
          {
            "name": "owner",
            "label": "Owner",
            "type": "text",
            "default": "Controller",
            "required": true
          }
        ]
      },
      {
        "eventType": "erp.ap_invoice.matched",
        "label": "Run AP Match",
        "idPrefix": "AP",
        "rowDescription": "AP three-way match run",
        "rowStatus": "Matched",
        "owner": "AP Analyst",
        "fields": [
          {
            "name": "invoiceNumber",
            "label": "Invoice Number",
            "type": "text",
            "default": "AP-INV-AUTO",
            "required": true
          },
          {
            "name": "vendor",
            "label": "Vendor",
            "type": "text",
            "default": "Northline Materials",
            "required": true
          },
          {
            "name": "poNumber",
            "label": "Purchase Order",
            "type": "text",
            "default": "PO-77818",
            "required": true
          },
          {
            "name": "amount",
            "label": "Amount",
            "type": "number",
            "default": "17890",
            "required": true
          },
          {
            "name": "matchStatus",
            "label": "Match Status",
            "type": "select",
            "default": "Matched",
            "required": true,
            "options": [
              "Matched",
              "Variance",
              "Needs Buyer",
              "Exception"
            ]
          },
          {
            "name": "varianceReason",
            "label": "Variance Reason",
            "type": "textarea",
            "default": "",
            "required": false
          },
          {
            "name": "owner",
            "label": "Owner",
            "type": "text",
            "default": "AP Analyst",
            "required": true
          }
        ]
      },
      {
        "eventType": "erp.close_task.completed",
        "label": "Complete Close Task",
        "idPrefix": "CLOSE",
        "rowDescription": "Close task completion",
        "rowStatus": "Completed",
        "owner": "Controller",
        "fields": [
          {
            "name": "taskId",
            "label": "Close Task ID",
            "type": "text",
            "default": "CLOSE-AUTO",
            "required": true
          },
          {
            "name": "period",
            "label": "Close Period",
            "type": "text",
            "default": "2026-06",
            "required": true
          },
          {
            "name": "taskName",
            "label": "Task Name",
            "type": "text",
            "default": "Revenue cutoff review",
            "required": true
          },
          {
            "name": "evidenceLink",
            "label": "Evidence Reference",
            "type": "text",
            "default": "sharepoint://close/evidence",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Completed",
            "required": true,
            "options": [
              "In Progress",
              "Completed",
              "Controller Review"
            ]
          },
          {
            "name": "owner",
            "label": "Owner",
            "type": "text",
            "default": "Controller",
            "required": true
          }
        ]
      },
      {
        "eventType": "erp.cash_receipt.posted",
        "label": "Post Cash Receipt",
        "idPrefix": "AR",
        "rowDescription": "Cash receipt posting",
        "rowStatus": "Posted",
        "owner": "AR Analyst",
        "fields": [
          {
            "name": "receiptId",
            "label": "Receipt ID",
            "type": "text",
            "default": "AR-AUTO",
            "required": true
          },
          {
            "name": "customer",
            "label": "Customer",
            "type": "text",
            "default": "CUST-2188 Meridian Health",
            "required": true
          },
          {
            "name": "amount",
            "label": "Amount",
            "type": "number",
            "default": "126500",
            "required": true
          },
          {
            "name": "receiptDate",
            "label": "Receipt Date",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "paymentMethod",
            "label": "Payment Method",
            "type": "select",
            "default": "ACH",
            "required": true,
            "options": [
              "ACH",
              "Wire",
              "Check",
              "Card"
            ]
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Posted",
            "required": true,
            "options": [
              "Ready to Post",
              "Posted",
              "Exception"
            ]
          }
        ]
      }
    ]
  },
  "procurement": {
    "title": "Procurement",
    "eyebrow": "Vendors, requisitions, POs, receiving",
    "description": "Manage requisitions, purchase orders, approvals, receiving exceptions, and vendor reviews.",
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
        "rowDescription": "Purchase requisition",
        "rowStatus": "Created",
        "owner": "Buyer",
        "fields": [
          {
            "name": "requisitionId",
            "label": "Requisition ID",
            "type": "text",
            "default": "REQ-AUTO",
            "required": true
          },
          {
            "name": "requester",
            "label": "Requester",
            "type": "text",
            "default": "Operations Planner",
            "required": true
          },
          {
            "name": "department",
            "label": "Department",
            "type": "select",
            "default": "Operations",
            "required": true,
            "options": [
              "Finance",
              "Procurement",
              "Inventory",
              "Operations",
              "Quality"
            ]
          },
          {
            "name": "itemDescription",
            "label": "Item Description",
            "type": "text",
            "default": "Packaging supplies",
            "required": true
          },
          {
            "name": "amount",
            "label": "Amount",
            "type": "number",
            "default": "24300",
            "required": true
          },
          {
            "name": "neededBy",
            "label": "Needed By",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "Pending Approval",
              "Approved"
            ]
          }
        ]
      },
      {
        "eventType": "erp.purchase_order.created",
        "label": "Create Purchase Order",
        "idPrefix": "PO",
        "rowDescription": "Purchase order",
        "rowStatus": "Created",
        "owner": "Buyer",
        "fields": [
          {
            "name": "poNumber",
            "label": "PO Number",
            "type": "text",
            "default": "PO-AUTO",
            "required": true
          },
          {
            "name": "vendor",
            "label": "Vendor",
            "type": "text",
            "default": "Northline Materials",
            "required": true
          },
          {
            "name": "buyer",
            "label": "Buyer",
            "type": "text",
            "default": "Buyer",
            "required": true
          },
          {
            "name": "amount",
            "label": "Amount",
            "type": "number",
            "default": "118400",
            "required": true
          },
          {
            "name": "deliveryDate",
            "label": "Delivery Date",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "Sent to Vendor",
              "Approved"
            ]
          }
        ]
      },
      {
        "eventType": "erp.purchase_order.approved",
        "label": "Approve PO",
        "idPrefix": "PO",
        "rowDescription": "Purchase order approval",
        "rowStatus": "Approved",
        "owner": "Procurement Manager",
        "fields": [
          {
            "name": "poNumber",
            "label": "PO Number",
            "type": "text",
            "default": "PO-77818",
            "required": true
          },
          {
            "name": "approver",
            "label": "Approver",
            "type": "text",
            "default": "Procurement Manager",
            "required": true
          },
          {
            "name": "decision",
            "label": "Decision",
            "type": "select",
            "default": "Approved",
            "required": true,
            "options": [
              "Approved",
              "Rejected",
              "Needs Revision"
            ]
          },
          {
            "name": "approvalNotes",
            "label": "Approval Notes",
            "type": "textarea",
            "default": "Approved for vendor fulfillment",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Approved",
            "required": true,
            "options": [
              "Approved",
              "Rejected",
              "Needs Revision"
            ]
          }
        ]
      },
      {
        "eventType": "erp.vendor.reviewed",
        "label": "Review Vendor",
        "idPrefix": "VEN",
        "rowDescription": "Vendor scorecard review",
        "rowStatus": "Reviewed",
        "owner": "Vendor Manager",
        "fields": [
          {
            "name": "vendorId",
            "label": "Vendor ID",
            "type": "text",
            "default": "VEN-204",
            "required": true
          },
          {
            "name": "vendorName",
            "label": "Vendor Name",
            "type": "text",
            "default": "Northline Materials",
            "required": true
          },
          {
            "name": "score",
            "label": "Score",
            "type": "number",
            "default": "98.4",
            "required": true
          },
          {
            "name": "riskRating",
            "label": "Risk Rating",
            "type": "select",
            "default": "Low",
            "required": true,
            "options": [
              "Low",
              "Moderate",
              "High"
            ]
          },
          {
            "name": "reviewNotes",
            "label": "Review Notes",
            "type": "textarea",
            "default": "Vendor remains active",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Reviewed",
            "required": true,
            "options": [
              "Reviewed",
              "Active",
              "Watchlist"
            ]
          }
        ]
      }
    ]
  },
  "inventory": {
    "title": "Inventory",
    "eyebrow": "Items, warehouses, lots, adjustments",
    "description": "Track item master, warehouse balances, lots, transfers, adjustments, cycle counts, and valuation.",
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
        "rowDescription": "Item master record",
        "rowStatus": "Created",
        "owner": "Inventory Manager",
        "fields": [
          {
            "name": "itemNumber",
            "label": "Item Number",
            "type": "text",
            "default": "ITEM-AUTO",
            "required": true
          },
          {
            "name": "itemName",
            "label": "Item Name",
            "type": "text",
            "default": "Clinical kit assembly",
            "required": true
          },
          {
            "name": "category",
            "label": "Category",
            "type": "select",
            "default": "Assembly",
            "required": true,
            "options": [
              "Raw Material",
              "Assembly",
              "Finished Good",
              "Service"
            ]
          },
          {
            "name": "uom",
            "label": "Unit of Measure",
            "type": "select",
            "default": "EA",
            "required": true,
            "options": [
              "EA",
              "BOX",
              "CASE",
              "LOT"
            ]
          },
          {
            "name": "standardCost",
            "label": "Standard Cost",
            "type": "number",
            "default": "42.50",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "Active",
              "Hold"
            ]
          }
        ]
      },
      {
        "eventType": "erp.inventory.adjustment.created",
        "label": "Create Adjustment",
        "idPrefix": "ADJ",
        "rowDescription": "Inventory adjustment",
        "rowStatus": "Created",
        "owner": "Inventory Analyst",
        "fields": [
          {
            "name": "adjustmentId",
            "label": "Adjustment ID",
            "type": "text",
            "default": "ADJ-AUTO",
            "required": true
          },
          {
            "name": "itemNumber",
            "label": "Item Number",
            "type": "text",
            "default": "ITEM-10024",
            "required": true
          },
          {
            "name": "warehouse",
            "label": "Warehouse",
            "type": "text",
            "default": "WH-WCUS-01",
            "required": true
          },
          {
            "name": "quantityDelta",
            "label": "Quantity Delta",
            "type": "number",
            "default": "-42",
            "required": true
          },
          {
            "name": "reason",
            "label": "Reason",
            "type": "textarea",
            "default": "Cycle count variance",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Pending Review",
            "required": true,
            "options": [
              "Created",
              "Pending Review",
              "Approved"
            ]
          }
        ]
      },
      {
        "eventType": "erp.inventory.transfer.created",
        "label": "Create Transfer",
        "idPrefix": "XFER",
        "rowDescription": "Warehouse transfer",
        "rowStatus": "Created",
        "owner": "Warehouse Lead",
        "fields": [
          {
            "name": "transferId",
            "label": "Transfer ID",
            "type": "text",
            "default": "XFER-AUTO",
            "required": true
          },
          {
            "name": "itemNumber",
            "label": "Item Number",
            "type": "text",
            "default": "ITEM-10024",
            "required": true
          },
          {
            "name": "fromWarehouse",
            "label": "From Warehouse",
            "type": "text",
            "default": "WH-WCUS-01",
            "required": true
          },
          {
            "name": "toWarehouse",
            "label": "To Warehouse",
            "type": "text",
            "default": "WH-EAST-01",
            "required": true
          },
          {
            "name": "quantity",
            "label": "Quantity",
            "type": "number",
            "default": "250",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "In Transit",
              "Received"
            ]
          }
        ]
      },
      {
        "eventType": "erp.cycle_count.approved",
        "label": "Approve Cycle Count",
        "idPrefix": "COUNT",
        "rowDescription": "Cycle count approval",
        "rowStatus": "Approved",
        "owner": "Inventory Manager",
        "fields": [
          {
            "name": "countId",
            "label": "Cycle Count ID",
            "type": "text",
            "default": "COUNT-AUTO",
            "required": true
          },
          {
            "name": "warehouse",
            "label": "Warehouse",
            "type": "text",
            "default": "WH-WCUS-01",
            "required": true
          },
          {
            "name": "itemNumber",
            "label": "Item Number",
            "type": "text",
            "default": "ITEM-10024",
            "required": true
          },
          {
            "name": "countedQty",
            "label": "Counted Quantity",
            "type": "number",
            "default": "14280",
            "required": true
          },
          {
            "name": "variance",
            "label": "Variance",
            "type": "number",
            "default": "-42",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Approved",
            "required": true,
            "options": [
              "Pending Review",
              "Approved",
              "Rejected"
            ]
          }
        ]
      }
    ]
  },
  "operations": {
    "title": "Operations",
    "eyebrow": "Work orders, quality, maintenance",
    "description": "Coordinate work orders, quality issues, maintenance, and demand planning readiness.",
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
        "owner": "Production Lead",
        "fields": [
          {
            "name": "workOrderId",
            "label": "Work Order ID",
            "type": "text",
            "default": "WO-AUTO",
            "required": true
          },
          {
            "name": "item",
            "label": "Item",
            "type": "text",
            "default": "Clinical kit assembly",
            "required": true
          },
          {
            "name": "quantity",
            "label": "Quantity",
            "type": "number",
            "default": "500",
            "required": true
          },
          {
            "name": "line",
            "label": "Production Line",
            "type": "text",
            "default": "Line 2",
            "required": true
          },
          {
            "name": "dueDate",
            "label": "Due Date",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Released",
            "required": true,
            "options": [
              "Created",
              "Released",
              "In Process"
            ]
          }
        ]
      },
      {
        "eventType": "erp.quality_issue.created",
        "label": "Create Quality Issue",
        "idPrefix": "QIR",
        "rowDescription": "Quality issue record",
        "rowStatus": "Created",
        "owner": "Quality Manager",
        "fields": [
          {
            "name": "qualityIssueId",
            "label": "Quality Issue ID",
            "type": "text",
            "default": "QIR-AUTO",
            "required": true
          },
          {
            "name": "subject",
            "label": "Subject",
            "type": "text",
            "default": "Supplier nonconformance",
            "required": true
          },
          {
            "name": "severity",
            "label": "Severity",
            "type": "select",
            "default": "High",
            "required": true,
            "options": [
              "Low",
              "Moderate",
              "High",
              "Critical"
            ]
          },
          {
            "name": "description",
            "label": "Issue Description",
            "type": "textarea",
            "default": "Documented supplier quality issue",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "CAPA Open",
            "required": true,
            "options": [
              "Created",
              "CAPA Open",
              "Closed"
            ]
          }
        ]
      },
      {
        "eventType": "erp.maintenance_order.scheduled",
        "label": "Schedule Maintenance",
        "idPrefix": "MAINT",
        "rowDescription": "Maintenance order",
        "rowStatus": "Scheduled",
        "owner": "Maintenance Lead",
        "fields": [
          {
            "name": "maintenanceId",
            "label": "Maintenance ID",
            "type": "text",
            "default": "MAINT-AUTO",
            "required": true
          },
          {
            "name": "asset",
            "label": "Asset",
            "type": "text",
            "default": "Line calibration station",
            "required": true
          },
          {
            "name": "maintenanceType",
            "label": "Maintenance Type",
            "type": "select",
            "default": "Calibration",
            "required": true,
            "options": [
              "Calibration",
              "Preventive",
              "Corrective"
            ]
          },
          {
            "name": "scheduledDate",
            "label": "Scheduled Date",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "owner",
            "label": "Owner",
            "type": "text",
            "default": "Maintenance Lead",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Scheduled",
            "required": true,
            "options": [
              "Scheduled",
              "In Progress",
              "Completed"
            ]
          }
        ]
      },
      {
        "eventType": "erp.plan.published",
        "label": "Publish Plan",
        "idPrefix": "PLAN",
        "rowDescription": "Demand plan publication",
        "rowStatus": "Published",
        "owner": "Planner",
        "fields": [
          {
            "name": "planId",
            "label": "Plan ID",
            "type": "text",
            "default": "PLAN-AUTO",
            "required": true
          },
          {
            "name": "horizon",
            "label": "Planning Horizon",
            "type": "text",
            "default": "2026-W3",
            "required": true
          },
          {
            "name": "planner",
            "label": "Planner",
            "type": "text",
            "default": "Operations Planner",
            "required": true
          },
          {
            "name": "version",
            "label": "Version",
            "type": "text",
            "default": "v5",
            "required": true
          },
          {
            "name": "notes",
            "label": "Notes",
            "type": "textarea",
            "default": "Updated demand plan",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Published",
            "required": true,
            "options": [
              "Draft",
              "Published",
              "Superseded"
            ]
          }
        ]
      }
    ]
  },
  "reports": {
    "title": "Reports",
    "eyebrow": "ERP analytics readiness",
    "description": "Prepare ERP marts for finance, procurement, inventory, operational throughput, and exception reporting.",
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
        "owner": "Analytics",
        "fields": [
          {
            "name": "reportId",
            "label": "Report ID",
            "type": "text",
            "default": "RPT-AUTO",
            "required": true
          },
          {
            "name": "reportName",
            "label": "Report Name",
            "type": "text",
            "default": "Executive finance summary",
            "required": true
          },
          {
            "name": "dateRange",
            "label": "Date Range",
            "type": "text",
            "default": "June 2026",
            "required": true
          },
          {
            "name": "outputTarget",
            "label": "Output Target",
            "type": "select",
            "default": "Power BI",
            "required": true,
            "options": [
              "Power BI",
              "CSV",
              "Snowflake Table"
            ]
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Run",
            "required": true,
            "options": [
              "Run",
              "Ready",
              "Failed"
            ]
          }
        ]
      },
      {
        "eventType": "erp.report.exported",
        "label": "Export Report",
        "idPrefix": "EXP",
        "rowDescription": "Report export",
        "rowStatus": "Exported",
        "owner": "Analytics",
        "fields": [
          {
            "name": "exportId",
            "label": "Export ID",
            "type": "text",
            "default": "EXP-AUTO",
            "required": true
          },
          {
            "name": "reportName",
            "label": "Report Name",
            "type": "text",
            "default": "Supplier performance",
            "required": true
          },
          {
            "name": "format",
            "label": "Format",
            "type": "select",
            "default": "CSV",
            "required": true,
            "options": [
              "CSV",
              "XLSX",
              "PDF"
            ]
          },
          {
            "name": "destination",
            "label": "Destination",
            "type": "text",
            "default": "SharePoint Reports",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Exported",
            "required": true,
            "options": [
              "Exported",
              "Failed"
            ]
          }
        ]
      },
      {
        "eventType": "erp.analytics.snapshot.created",
        "label": "Create Snapshot",
        "idPrefix": "SNAP",
        "rowDescription": "Analytics snapshot",
        "rowStatus": "Created",
        "owner": "Data Engineering",
        "fields": [
          {
            "name": "snapshotId",
            "label": "Snapshot ID",
            "type": "text",
            "default": "SNAP-AUTO",
            "required": true
          },
          {
            "name": "subjectArea",
            "label": "Subject Area",
            "type": "select",
            "default": "Finance",
            "required": true,
            "options": [
              "Finance",
              "Procurement",
              "Inventory",
              "Operations"
            ]
          },
          {
            "name": "asOfDate",
            "label": "As Of Date",
            "type": "date",
            "default": "",
            "required": true
          },
          {
            "name": "warehouse",
            "label": "Target Warehouse",
            "type": "text",
            "default": "Snowflake MARTS_DEV",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "Published"
            ]
          }
        ]
      },
      {
        "eventType": "erp.reconciliation.reported",
        "label": "Run Reconciliation",
        "idPrefix": "REC",
        "rowDescription": "Reconciliation run",
        "rowStatus": "Run",
        "owner": "Controller",
        "fields": [
          {
            "name": "reconciliationId",
            "label": "Reconciliation ID",
            "type": "text",
            "default": "REC-AUTO",
            "required": true
          },
          {
            "name": "sourceSystem",
            "label": "Source System",
            "type": "text",
            "default": "ERP Subledger",
            "required": true
          },
          {
            "name": "targetSystem",
            "label": "Target System",
            "type": "text",
            "default": "General Ledger",
            "required": true
          },
          {
            "name": "period",
            "label": "Period",
            "type": "text",
            "default": "2026-06",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Run",
            "required": true,
            "options": [
              "Run",
              "Exception",
              "Balanced"
            ]
          }
        ]
      }
    ]
  },
  "administration": {
    "title": "Administration",
    "eyebrow": "Users, security, integrations, data lake",
    "description": "Configure roles, integrations, audit evidence, approval policy, and data lake telemetry.",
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
        "owner": "System Administrator",
        "fields": [
          {
            "name": "userId",
            "label": "User ID",
            "type": "text",
            "default": "USR-AUTO",
            "required": true
          },
          {
            "name": "fullName",
            "label": "Full Name",
            "type": "text",
            "default": "ERP Controller",
            "required": true
          },
          {
            "name": "email",
            "label": "Email",
            "type": "email",
            "default": "controller@meridian.example",
            "required": true
          },
          {
            "name": "role",
            "label": "Role",
            "type": "select",
            "default": "Controller",
            "required": true,
            "options": [
              "Controller",
              "Buyer",
              "Inventory Manager",
              "Operations Planner",
              "System Administrator"
            ]
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "Active",
              "Disabled"
            ]
          }
        ]
      },
      {
        "eventType": "erp.admin.role.updated",
        "label": "Update Role",
        "idPrefix": "ROLE",
        "rowDescription": "Role permission update",
        "rowStatus": "Updated",
        "owner": "System Administrator",
        "fields": [
          {
            "name": "roleId",
            "label": "Role ID",
            "type": "text",
            "default": "ROLE-CONTROLLER",
            "required": true
          },
          {
            "name": "roleName",
            "label": "Role Name",
            "type": "text",
            "default": "Controller",
            "required": true
          },
          {
            "name": "permissions",
            "label": "Permissions",
            "type": "textarea",
            "default": "finance.manage, reports.view, approvals.approve",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Updated",
            "required": true,
            "options": [
              "Updated",
              "Pending Review"
            ]
          }
        ]
      },
      {
        "eventType": "erp.admin.integration.created",
        "label": "Create Integration",
        "idPrefix": "INT",
        "rowDescription": "Integration connection",
        "rowStatus": "Created",
        "owner": "Data Engineering",
        "fields": [
          {
            "name": "integrationId",
            "label": "Integration ID",
            "type": "text",
            "default": "INT-AUTO",
            "required": true
          },
          {
            "name": "systemName",
            "label": "System Name",
            "type": "text",
            "default": "Snowflake",
            "required": true
          },
          {
            "name": "integrationType",
            "label": "Integration Type",
            "type": "select",
            "default": "Analytics Feed",
            "required": true,
            "options": [
              "Analytics Feed",
              "API",
              "File Export",
              "Webhook"
            ]
          },
          {
            "name": "endpoint",
            "label": "Endpoint/Target",
            "type": "text",
            "default": "MARTS_DEV.ERP",
            "required": true
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Created",
            "required": true,
            "options": [
              "Created",
              "Testing",
              "Active"
            ]
          }
        ]
      },
      {
        "eventType": "erp.admin.audit.exported",
        "label": "Export Audit Log",
        "idPrefix": "AUD",
        "rowDescription": "Audit evidence export",
        "rowStatus": "Exported",
        "owner": "Auditor",
        "fields": [
          {
            "name": "exportId",
            "label": "Export ID",
            "type": "text",
            "default": "AUD-AUTO",
            "required": true
          },
          {
            "name": "dateRange",
            "label": "Date Range",
            "type": "text",
            "default": "June 2026",
            "required": true
          },
          {
            "name": "scope",
            "label": "Scope",
            "type": "select",
            "default": "All ERP Events",
            "required": true,
            "options": [
              "All ERP Events",
              "Finance",
              "Procurement",
              "Security"
            ]
          },
          {
            "name": "format",
            "label": "Format",
            "type": "select",
            "default": "JSON",
            "required": true,
            "options": [
              "JSON",
              "CSV",
              "PDF"
            ]
          },
          {
            "name": "status",
            "label": "Status",
            "type": "select",
            "default": "Exported",
            "required": true,
            "options": [
              "Exported",
              "Failed"
            ]
          }
        ]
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
    normalized.includes("verified") ||
    normalized.includes("posted") ||
    normalized.includes("published") ||
    normalized.includes("completed") ||
    normalized.includes("exported") ||
    normalized.includes("refreshed")
  ) return "good";

  if (
    normalized.includes("urgent") ||
    normalized.includes("exception") ||
    normalized.includes("risk") ||
    normalized.includes("hold") ||
    normalized.includes("capa") ||
    normalized.includes("pending") ||
    normalized.includes("needs") ||
    normalized.includes("created") ||
    normalized.includes("requested") ||
    normalized.includes("flagged") ||
    normalized.includes("escalated")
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

function initialValuesFor(action) {
  return Object.fromEntries(
    (action.fields || []).map((field) => {
      if (field.type === "date" && !field.default) {
        return [field.name, new Date().toISOString().slice(0, 10)];
      }

      return [field.name, field.default ?? ""];
    })
  );
}

function ModalField({ field, value, onChange }) {
  const fieldId = `field-${field.name}`;

  if (field.type === "textarea") {
    return (
      <label className="modal-field" htmlFor={fieldId}>
        <span>{field.label}</span>
        <textarea
          id={fieldId}
          required={field.required}
          value={value}
          onChange={(event) => onChange(field.name, event.target.value)}
        />
      </label>
    );
  }

  if (field.type === "select") {
    return (
      <label className="modal-field" htmlFor={fieldId}>
        <span>{field.label}</span>
        <select
          id={fieldId}
          required={field.required}
          value={value}
          onChange={(event) => onChange(field.name, event.target.value)}
        >
          {(field.options || []).map((option) => (
            <option key={option} value={option}>{option}</option>
          ))}
        </select>
      </label>
    );
  }

  return (
    <label className="modal-field" htmlFor={fieldId}>
      <span>{field.label}</span>
      <input
        id={fieldId}
        type={field.type || "text"}
        required={field.required}
        value={value}
        onChange={(event) => onChange(field.name, event.target.value)}
      />
    </label>
  );
}

function ActionFormModal({ formState, onClose, onSubmit }) {
  const [values, setValues] = useState({});

  useEffect(() => {
    if (formState?.action) {
      setValues(initialValuesFor(formState.action));
    }
  }, [formState]);

  if (!formState) {
    return null;
  }

  const { moduleConfig, action } = formState;

  function updateValue(name, value) {
    setValues((current) => ({
      ...current,
      [name]: value
    }));
  }

  function submit(event) {
    event.preventDefault();
    onSubmit(values);
  }

  return (
    <div className="modal-backdrop" role="presentation">
      <section className="modal-card" role="dialog" aria-modal="true" aria-label={action.label}>
        <div className="modal-header">
          <div>
            <p className="eyebrow">{moduleConfig.title}</p>
            <h2>{action.label}</h2>
            <span>Review and edit the data before creating the worklist row and data lake event.</span>
          </div>

          <button className="ghost-button" type="button" onClick={onClose}>Close</button>
        </div>

        <form onSubmit={submit}>
          <div className="modal-grid">
            {(action.fields || []).map((field) => (
              <ModalField
                key={field.name}
                field={field}
                value={values[field.name] ?? ""}
                onChange={updateValue}
              />
            ))}
          </div>

          <div className="modal-actions">
            <button className="ghost-button" type="button" onClick={onClose}>Cancel</button>
            <button type="submit">Submit {action.label}</button>
          </div>
        </form>
      </section>
    </div>
  );
}

function createActionRow(action, moduleKey, moduleConfig, values) {
  const idCandidate =
    values.journalId ||
    values.invoiceNumber ||
    values.taskId ||
    values.receiptId ||
    values.requisitionId ||
    values.poNumber ||
    values.vendorId ||
    values.itemNumber ||
    values.adjustmentId ||
    values.transferId ||
    values.countId ||
    values.workOrderId ||
    values.qualityIssueId ||
    values.maintenanceId ||
    values.planId ||
    values.reportId ||
    values.exportId ||
    values.snapshotId ||
    values.reconciliationId ||
    values.userId ||
    values.roleId ||
    values.integrationId ||
    values.auditId ||
    values.donorCaseId ||
    values.consentId ||
    values.screeningId ||
    values.eligibilityId ||
    values.deferralId ||
    values.evidenceId ||
    values.appointmentId ||
    values.vendorWindowId ||
    values.followUpId ||
    values.reviewId ||
    values.dispositionId ||
    values.labReadinessId ||
    values.escalationId ||
    values.deviationId ||
    values.capaId ||
    values.releaseId ||
    values.requestId ||
    values.exceptionId ||
    values.collectionId ||
    values.accessReviewId;

  const id = String(idCandidate || "").trim() && !String(idCandidate).includes("AUTO")
    ? String(idCandidate).trim()
    : makeId(action.idPrefix || moduleConfig.idPrefix || moduleKey.toUpperCase());

  const description =
    values.description ||
    values.itemDescription ||
    values.reportName ||
    values.taskName ||
    values.vendorName ||
    values.itemName ||
    values.subject ||
    values.donorDisplayName ||
    values.referralSource ||
    values.evidenceType ||
    values.appointmentType ||
    values.disposition ||
    values.auditScope ||
    values.documentType ||
    action.rowDescription ||
    action.label;

  const status =
    values.status ||
    values.matchStatus ||
    values.decision ||
    values.reviewOutcome ||
    values.verificationStatus ||
    values.outcome ||
    values.readinessStatus ||
    action.rowStatus ||
    "Submitted";

  const owner =
    values.owner ||
    values.approver ||
    values.buyer ||
    values.requester ||
    values.verifiedBy ||
    values.reviewer ||
    values.auditor ||
    values.assignedTo ||
    values.requestedFrom ||
    values.provider ||
    action.owner ||
    moduleConfig.owner ||
    "Operations";

  return {
    id,
    description,
    status,
    owner,
    createdAt: new Date().toISOString(),
    sourceAction: action.label,
    sourceEventType: action.eventType,
    formData: values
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
  const [activeForm, setActiveForm] = useState(null);
  const [lastSubmission, setLastSubmission] = useState(null);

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
    const storageKey = `${modulePrefix}-table-snapshot-forms-v2-${dateKey}`;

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
      tableNames: Object.keys(tables),
      schemaVersion: "forms-v2"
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

  function openActionForm(moduleKey, action) {
    setActiveForm({
      moduleKey,
      moduleConfig: moduleConfigs[moduleKey],
      action
    });

    emitDomainEvent(`${modulePrefix}.form.opened`, {
      aggregateType: "form",
      aggregateId: action.eventType,
      module: moduleConfigs[moduleKey].title,
      action: action.label
    });
  }

  function submitActionForm(values) {
    if (!activeForm) return;

    const { moduleKey, moduleConfig, action } = activeForm;
    const row = createActionRow(action, moduleKey, moduleConfig, values);

    setWorklists((current) => ({
      ...current,
      [moduleKey]: [row, ...(current[moduleKey] || [])]
    }));

    emitDomainEvent(action.eventType, {
      aggregateType: moduleKey,
      aggregateId: row.id,
      module: moduleConfig.title,
      action: action.label,
      formData: values,
      row
    });

    emitDomainEvent(`${modulePrefix}.table.row.created`, {
      aggregateType: "table",
      aggregateId: `${modulePrefix}.${moduleKey}.${row.id}`,
      table: moduleKey,
      row,
      formData: values,
      schemaVersion: "forms-v2"
    });

    setLastSubmission({
      module: moduleConfig.title,
      action: action.label,
      rowId: row.id
    });

    setActiveForm(null);
  }

  let content = <DashboardPage worklists={worklists} />;

  if (key !== "dashboard" && key !== "administration") {
    content = (
      <ModulePage
        moduleKey={key}
        config={moduleConfigs[key]}
        rows={worklists[key] || []}
        onAction={openActionForm}
      />
    );
  }

  if (key === "administration") {
    content = <AdministrationPage worklists={worklists} onAction={openActionForm} />;
  }

  return (
    <>
      <PortfolioRibbon />

      <div className={`${classPrefix}-shell`}>
        <aside className={`${classPrefix}-sidebar`}>
          <div className={`${classPrefix}-product`}>
            <span className={`${classPrefix}-product-mark`}>E</span>
            <div>
              <strong>{appName}</strong>
              <small>Finance & Operations</small>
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
          {lastSubmission && (
            <div className="submission-toast">
              <strong>{lastSubmission.action} submitted</strong>
              <span>{lastSubmission.module} row {lastSubmission.rowId} was added and written to the data lake event stream.</span>
            </div>
          )}

          {content}
        </main>
      </div>

      <ActionFormModal
        formState={activeForm}
        onClose={() => setActiveForm(null)}
        onSubmit={submitActionForm}
      />
    </>
  );
}

export default App;
