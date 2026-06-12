# ERP Screenshot Alignment

Date: 2026-06-12

## Visual Reference Status

No screenshot, Figma, PDF, or image reference assets were found under:

```text
docs/
app/
data/
```

This alignment is therefore based on the approved roadmap text and the existing frontend implementation in `app/frontend/src/App.jsx` and `app/frontend/src/styles.css`.

## Existing UI Shape

Current UI after ERP-02-01:

- Single-page React admin console.
- Dark left sidebar.
- Light workspace.
- ERP Dashboard and transactional placeholder pages.
- Simulator dashboard, domain sample pages, exports page, and health page remain available under the simulator group.
- Reusable components for panels, metrics, snapshots, lists, and data tables.
- Action buttons for seed generation, incremental generation, validation, export batch, and continuous runner controls.

Current navigation:

```text
ERP Home
  ERP Dashboard

Finance
  General Ledger
  Accounts Payable
  Accounts Receivable
  Fixed Assets

Procurement
  Procurement

Inventory
  Inventory

Reporting
  Financial Reporting

Administration
  ERP Administration
  Audit Log

Simulator
Simulator Dashboard
Customers
Vendors
Items
Simulator Inventory
Production Orders
Simulator Finance
Simulator Procurement
Quality
Exports
Simulator Health
```

Target roadmap navigation:

```text
ERP Home

Finance
  General Ledger
  Accounts Payable
  Accounts Receivable
  Fixed Assets
  Cash Management

Procurement
  Vendors
  Requisitions
  Purchase Orders
  Receiving
  Invoice Matching

Inventory
  Item Master
  Warehouses
  Inventory Transactions
  Transfers
  Cycle Counts

Reporting
  Trial Balance
  AP Aging
  AR Aging
  Inventory Valuation
  Asset Register
  Financial Statements

Administration
  Fiscal Calendar
  Approval Rules
  Tax Codes
  Numbering Sequences
  Roles & Permissions
  Workflow Configuration
  Audit Log
```

## Alignment Findings

| Area | Existing UI | Roadmap Target | Alignment |
| --- | --- | --- | --- |
| Shell | Dark sidebar and light workspace | Navy/white/blue enterprise ERP shell | Partial |
| Navigation | Grouped ERP module navigation plus simulator group | ERP module hierarchy | Aligned for shell |
| Tables | Generic sample data tables exist | Domain records and reports | Partial |
| Actions | Toolbar buttons and browser confirms | Modal-first workflows with preview | Missing |
| Forms | No domain create/edit forms found | Modal forms per workflow | Missing |
| Preview | No preview panels or preview routes | Preview before commit | Missing |
| Audit visibility | Audit Log placeholder acknowledges `metadata/workflow_operations.json` | Filterable ERP audit log | Partial |
| Admin | ERP Administration placeholder exists | Role-aware ERP Administration | Partial |
| Visual assets | No screenshots/assets found | Approved screenshots/Figma should drive final alignment | Missing input |
| Responsive base | CSS includes responsive shell/table patterns | All ERP pages should preserve layout on mobile/desktop | Partial |

## Design System Observations

Current CSS tokens:

```text
background: #f4f6f8
surface: #ffffff
sidebar: #192124
line: #d8e0e3
primary accent: #117c7a
muted text: #65737b
```

The current UI is clean and enterprise-appropriate, but it reads more teal/charcoal than the roadmap's navy/white/blue direction. Future implementation should move primary actions and active states toward blue while preserving the restrained internal-tool style.

## Modal Workflow Requirements

For each future workflow page, align the UI to this pattern:

```text
List/table view
-> Add/Edit/Action button
-> Modal form
-> Validate inline
-> Preview panel or preview modal state
-> Commit button
-> API commit with X-Confirm-Generation: true
-> Updated table state
-> Audit event visible in Audit Log
```

Avoid using browser `window.confirm` for ERP domain workflows. It is acceptable for the existing simulator controls until they are intentionally redesigned.

## Screenshot Needs

Before pixel-level alignment, obtain or create approved references for:

- ERP Home dashboard.
- Finance General Ledger list/detail.
- Chart of Accounts modal and preview state.
- Journal Entry modal and balanced/unbalanced validation states.
- ERP Administration page.
- Audit Log page.
- Mobile sidebar/table behavior.

## Implementation Guidance

Reuse the current shell and table components where practical. ERP-02-01 added grouped navigation and shell placeholders. Future UI work should add:

- Dedicated ERP route state.
- Modal component.
- Form field components.
- Preview summary component.
- Audit log table component.
- Role/access state display only if it reflects real RBAC behavior.
