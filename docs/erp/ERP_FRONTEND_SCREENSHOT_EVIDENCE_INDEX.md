# ERP Frontend Screenshot Evidence Index

Task: `ERP-FRONTEND-QA-00`
Date: 2026-06-15 local / 2026-06-16 UTC evidence capture
Status: QA remediation screenshots generated locally; binaries not staged

## Evidence Location

Local evidence path:

```text
metadata/visual_audit/erp/frontend_qa/current/
```

Manifest:

```text
metadata/visual_audit/erp/frontend_qa/current/manifest.json
```

ERP-QA-REMEDIATION-01 focused evidence:

```text
metadata/visual_audit/erp/qa_remediation_01/current/
```

Environment file:

```text
metadata/visual_audit/erp/frontend_qa/current/capture-environment.txt
```

This directory contains generated QA screenshots and metadata. It is intentionally left uncommitted because the repository does not have an established committed-binary screenshot policy and `metadata/visual_audit/` is currently untracked local evidence.

## Capture Summary

| Item | Result |
| --- | --- |
| Browser | Installed Chrome through CDP. |
| Browser plugin | Not available. |
| Playwright | Not installed; no dependency added. |
| Base URL | Original QA used `http://127.0.0.1:5295`; remediation rerun used `http://127.0.0.1:5298`. |
| Viewports | Desktop, tablet, mobile. |
| Route/viewport screenshots | 78. |
| Modal screenshots | 8. |
| Total screenshots | 86. |
| Original route failures | 9 route/viewport failures across 3 routes before remediation. |
| Current modal probe follow-ups | 0 after `ERP-QA-REMEDIATION-01`; Subledger is classified as intentionally gated. |
| Raw JSON findings | 0 visible raw JSON samples detected. |
| Remediation route failures | 0 after `ERP-QA-REMEDIATION-00` focused and full reruns. |

## Route Screenshot Index

| Route | Desktop screenshot | Tablet screenshot | Mobile screenshot | Required evidence state | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `/` | `erp-root-desktop.png` | `erp-root-tablet.png` | `erp-root-mobile.png` | Dashboard redirect/shell. | Pass | Redirects to `/erp-dashboard`. |
| `/erp-dashboard` | `erp-erp-dashboard-desktop.png` | `erp-erp-dashboard-tablet.png` | `erp-erp-dashboard-mobile.png` | ERP dashboard and launch-disabled context. | Pass | No raw JSON. |
| `/finance/general-ledger` | `erp-finance-general-ledger-desktop.png` | `erp-finance-general-ledger-tablet.png` | `erp-finance-general-ledger-mobile.png` | GL tables/actions/status. | Pass | Modal evidence also captured. |
| `/finance/subledger-posting` | `erp-finance-subledger-posting-desktop.png` | `erp-finance-subledger-posting-tablet.png` | `erp-finance-subledger-posting-mobile.png` | Posting workbench. | Pass with gated workflow | `Create Posting Run` disabled state now has helper copy and probe metadata. |
| `/finance/cash-management` | `erp-finance-cash-management-desktop.png` | `erp-finance-cash-management-tablet.png` | `erp-finance-cash-management-mobile.png` | Cash/bank/reconciliation page. | Pass | Remediated in `ERP-QA-REMEDIATION-00`; focused screenshots also available as `erp-qa-remediation-00-finance-cash-management-*`. |
| `/finance/accounts-payable` | `erp-finance-accounts-payable-desktop.png` | `erp-finance-accounts-payable-tablet.png` | `erp-finance-accounts-payable-mobile.png` | AP tables/actions/status. | Pass | Modal evidence also captured. |
| `/finance/accounts-receivable` | `erp-finance-accounts-receivable-desktop.png` | `erp-finance-accounts-receivable-tablet.png` | `erp-finance-accounts-receivable-mobile.png` | AR tables/actions/status. | Pass | `Create Customer` modal evidence passes in remediation-01. |
| `/procurement` | `erp-procurement-desktop.png` | `erp-procurement-tablet.png` | `erp-procurement-mobile.png` | Procurement and receiving workbench. | Pass | `Create Requisition` modal evidence passes in remediation-01. |
| `/inventory` | `erp-inventory-desktop.png` | `erp-inventory-tablet.png` | `erp-inventory-mobile.png` | Inventory workbench. | Pass | Inventory modal scope issue fixed during `ERP-QA-REMEDIATION-00`. |
| `/finance/fixed-assets` | `erp-finance-fixed-assets-desktop.png` | `erp-finance-fixed-assets-tablet.png` | `erp-finance-fixed-assets-mobile.png` | Fixed asset lifecycle workbench. | Pass | No raw JSON. |
| `/reporting` | `erp-reporting-desktop.png` | `erp-reporting-tablet.png` | `erp-reporting-mobile.png` | Financial reporting/close page. | Pass | Remediated in `ERP-QA-REMEDIATION-00`; focused screenshots also available as `erp-qa-remediation-00-reporting-*`. |
| `/planning/budget-management` | `erp-planning-budget-management-desktop.png` | `erp-planning-budget-management-tablet.png` | `erp-planning-budget-management-mobile.png` | Budget planning page. | Pass | `Create Version` modal evidence passes in remediation-01. |
| `/planning/forecast-management` | `erp-planning-forecast-management-desktop.png` | `erp-planning-forecast-management-tablet.png` | `erp-planning-forecast-management-mobile.png` | Forecast planning page. | Pass | No raw JSON. |
| `/administration` | `erp-administration-desktop.png` | `erp-administration-tablet.png` | `erp-administration-mobile.png` | Admin/RBAC/diagnostics page. | Pass | `Create Config` modal evidence passes in remediation-01. |
| `/administration/audit-log` | `erp-administration-audit-log-desktop.png` | `erp-administration-audit-log-tablet.png` | `erp-administration-audit-log-mobile.png` | Audit ledger page. | Pass | Remediated in `ERP-QA-REMEDIATION-00`; focused screenshots also available as `erp-qa-remediation-00-administration-audit-log-*`. |
| `/dashboard` | `erp-dashboard-desktop.png` | `erp-dashboard-tablet.png` | `erp-dashboard-mobile.png` | Simulator dashboard. | Pass | Legacy simulator surface. |
| `/customers` | `erp-customers-desktop.png` | `erp-customers-tablet.png` | `erp-customers-mobile.png` | Customer sample lists. | Pass | No raw JSON. |
| `/vendors` | `erp-vendors-desktop.png` | `erp-vendors-tablet.png` | `erp-vendors-mobile.png` | Vendor sample lists. | Pass | No raw JSON. |
| `/items` | `erp-items-desktop.png` | `erp-items-tablet.png` | `erp-items-mobile.png` | Item/material sample lists. | Pass | No raw JSON. |
| `/simulator/inventory` | `erp-simulator-inventory-desktop.png` | `erp-simulator-inventory-tablet.png` | `erp-simulator-inventory-mobile.png` | Simulator inventory lists. | Pass | No raw JSON. |
| `/production-orders` | `erp-production-orders-desktop.png` | `erp-production-orders-tablet.png` | `erp-production-orders-mobile.png` | Production order samples. | Pass | No raw JSON. |
| `/finance` | `erp-finance-desktop.png` | `erp-finance-tablet.png` | `erp-finance-mobile.png` | Simulator finance samples. | Pass | No raw JSON. |
| `/simulator/procurement` | `erp-simulator-procurement-desktop.png` | `erp-simulator-procurement-tablet.png` | `erp-simulator-procurement-mobile.png` | Simulator procurement samples. | Pass | No raw JSON. |
| `/quality` | `erp-quality-desktop.png` | `erp-quality-tablet.png` | `erp-quality-mobile.png` | Quality sample lists. | Pass | No raw JSON. |
| `/exports` | `erp-exports-desktop.png` | `erp-exports-tablet.png` | `erp-exports-mobile.png` | Export manifest/files. | Pass | No activation performed. |
| `/health` | `erp-health-desktop.png` | `erp-health-tablet.png` | `erp-health-mobile.png` | Simulator health and validation logs. | Pass | No raw JSON. |

## Modal Screenshot Index

| Probe | Route | Screenshot | Required evidence state | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| GL create journal | `/finance/general-ledger` | `modal-gl-create-journal-desktop.png` | Preview and Commit controls visible. | Pass | `Create Journal Entry` opened. |
| Subledger create run | `/finance/subledger-posting` | `modal-subledger-create-run-desktop.png` | Posting run workflow opens when available. | Pass with gated workflow | Button is present and disabled when no selectable source documents exist; helper copy is visible. |
| AP create vendor | `/finance/accounts-payable` | `modal-ap-create-vendor-desktop.png` | Preview and Commit controls visible. | Pass | `Create Vendor` opened. |
| AR create customer | `/finance/accounts-receivable` | `modal-ar-create-customer-desktop.png` | Customer workflow opens when available. | Pass | Modal opens with Preview and Commit controls. |
| Procurement create requisition | `/procurement` | `modal-procurement-create-requisition-desktop.png` | Requisition workflow opens when available. | Pass | Modal opens with Preview and Commit controls. |
| Inventory create item | `/inventory` | `modal-inventory-create-item-desktop.png` | Item workflow opens when available. | Pass | `itemTypes` scope issue fixed during `ERP-QA-REMEDIATION-00`. |
| Budget create version | `/planning/budget-management` | `modal-budget-create-version-desktop.png` | Budget version workflow opens when available. | Pass | Modal opens with Preview and Commit controls. |
| Admin create config | `/administration` | `modal-admin-create-config-desktop.png` | Admin config workflow opens for authorized/admin state. | Pass | Modal opens with Preview and Commit controls. |

## Evidence Interpretation

HTTP route smoke proves the built SPA shell returns for every route. The screenshot evidence proves a stronger claim: whether the lazy module actually renders visible UI after navigation. After `ERP-QA-REMEDIATION-01`, focused and full browser evidence show 0 rendered route failures, 0 modal/workflow failures, and 0 console events.
