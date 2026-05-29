# Implementation Backlog

Status: active implementation backlog. Initial cleanup and scaffold are complete.

## Iteration 1: Repo Cleanup

Commit name: `repo cleanup`

Tasks:

```text
[x] Replace old README commands with actual simulator setup commands
[x] Add requirements.txt
[x] Replace .env.example with simulator-specific placeholders
[x] Remove Docker files
[x] Remove uv.lock
[x] Remove or archive Airflow, dbt, dlt, Snowflake, Power BI, and SharePoint implementation files
[x] Replace structure tests with simulator structure tests
[x] Update GitHub Actions to pip-based validation
```

Done:

```text
No Docker
No uv
No downstream implementation code
No secrets committed
Tests reflect simulator target
```

## Iteration 2: Contracts and Source DDL

Commit name: `docs contracts`

Tasks:

```text
[ ] Add SQL source DDL for NetSuite-like entities
[ ] Add SQL source DDL for SAP HANA-like entities
[ ] Add source metadata contract tests
[ ] Add sample queries for row counts and freshness
```

Done:

```text
Source tables are documented
Relationships are clear
DDL is source-shaped, not warehouse-shaped
```

## Iteration 3: Data Model and Persistence Scaffold

Commit name: `data model`

Tasks:

```text
[ ] Create app/backend scaffold
[ ] Add database models
[ ] Add migration strategy if needed
[ ] Add seed reference data for sites, subsidiaries, plants, accounts, materials
```

Done:

```text
Local database can be initialized
Reference data loads successfully
Core relationships validate
```

## Iteration 4: Generator Scripts

Commit name: `generator scripts`

Tasks:

```text
[ ] Build generate_seed_data.py
[ ] Build generate_netsuite_finance_data.py
[ ] Build generate_sap_operations_data.py
[ ] Build generate_incremental_events.py
[ ] Add deterministic seed mode
[ ] Add late-arriving records, updates, soft deletes, cancellations, and schema drift examples
```

Done:

```text
Seed generation works
Incremental generation works
Generated row volumes are realistic
Validation passes
```

## Iteration 5: Backend Scaffold

Commit name: `backend scaffold`

Tasks:

```text
[ ] Add health endpoint
[ ] Add simulator status endpoint
[ ] Add generation run endpoints
[ ] Add row count endpoint
[ ] Add NetSuite-like read endpoints
[ ] Add SAP-like read endpoints
[ ] Add monitoring endpoints
[ ] Add export batch endpoint
```

Done:

```text
API starts locally
Health check returns OK
Core endpoints return data
Tests cover endpoint contracts
```

## Iteration 6: Frontend Scaffold

Commit name: `frontend scaffold`

Tasks:

```text
[ ] Create internal admin layout
[ ] Add simulator dashboard
[ ] Add row counts and status views
[ ] Add finance and operations tables
[ ] Add generation jobs view
[ ] Add freshness, schema drift, and data quality views
[ ] Connect to backend API
```

Done:

```text
UI runs locally
Core navigation works
Dashboard reflects backend state
No marketing-style landing page
```

## Iteration 7: Validation and Export

Commit name: `validation scripts`

Tasks:

```text
[ ] Build validate_erp_data.py
[ ] Build export_source_batches.py
[ ] Add manifest generation
[ ] Add generated data size checks
[ ] Add foreign key and watermark checks
```

Done:

```text
Export batch created
Manifest includes row counts and watermarks
Validation catches seeded issues
```

## Iteration 8: Azure Docs and Hosting Readiness

Commit name: `azure docs`

Tasks:

```text
[x] Confirm App Service startup command
[x] Document database migration/deployment steps
[x] Document App Settings
[x] Document export storage setup
[x] Add cost controls
```

Done:

```text
No Docker deployment path
No Kubernetes references
Azure resource reuse strategy documented
```

## Iteration 9: Continuous Simulator Controls

Commit name: `continuous simulator controls`

Tasks:

```text
[x] Add shared generation service for CLI and API controls
[x] Add local continuous generation runner
[x] Track generator status, run history, validation result, and cycle logs
[x] Add API endpoints for status, logs, seed, incremental, and validation triggers
[x] Keep continuous start guarded and operator-owned from a terminal
[x] Add export manifest checksums and extraction batch IDs
[x] Add admin UI controls and latest run/validation views
[x] Add service/API tests
```

Done:

```text
Continuous local runs are supported without Docker, uv, Kubernetes, or external schedulers
Generated bulk data and exports remain ignored
Writes use staging/temp-file safety patterns
```

## Iteration 10: PostgreSQL Persistence Path

Commit name: `add postgres persistence path`

Tasks:

```text
[x] Add PostgreSQL source database DDL
[x] Add optional DatabaseSourceStore behind SIMULATOR_STORAGE_BACKEND
[x] Keep csv as the default local mode
[x] Add init, seed-load, and database export scripts
[x] Add API storage health/database connectivity details
[x] Add tests for CSV and DB storage abstractions without external services
[x] Update Azure Database for PostgreSQL docs and app settings
```

Done:

```text
Local smoke tests do not require PostgreSQL
Database mode can be enabled with SIMULATOR_STORAGE_BACKEND=postgresql and SIMULATOR_DATABASE_URL
No Azure resources are provisioned
No generated bulk data is committed
```

## Iteration 11: Azure Deployment Packaging

Commit name: `package azure app service deployment`

Tasks:

```text
[x] Add App Service startup helper
[x] Serve built frontend assets from FastAPI for single-App-Service hosting
[x] Add same-origin frontend/API production build guidance
[x] Add Azure app settings reference
[x] Add no-provision Azure CLI checklist
[x] Document PostgreSQL production data flow
[x] Add production packaging smoke tests
```

Done:

```text
App deploy path is documented without provisioning Azure resources
No Docker, uv, Kubernetes, or downstream platform assets are introduced
CSV default tests still pass
```

## Iteration 12: Pre-Azure Hardening

Commit name: `harden pre azure deployment`

Tasks:

```text
[x] Add app version/build metadata to health and dashboard responses
[x] Require explicit confirmation for seed, incremental, and export API writes
[x] Add bounded continuous generation guardrails
[x] Improve admin UI branding, readability, empty/loading/error states, and guarded controls
[x] Expose latest export manifest details in the admin UI
[x] Add local preflight script for frontend build, env docs, ignore rules, forbidden artifacts, staged secrets, generated data, and large files
[x] Add demo walkthrough and preflight documentation
```

Done:

```text
Simulator is safer for demo and pre-Azure packaging
No Azure resources are provisioned
No Docker, uv, Kubernetes, or downstream implementation assets are introduced
Generated data and frontend build output remain ignored
```

## Ongoing GitHub Workflow

Before each push:

```text
[ ] Run tests if present
[ ] Check secrets
[ ] Check generated data size
[ ] Update README
[ ] Update tree snapshot if sync-tree is available
```

Each iteration is done when:

```text
work committed
GitHub remote verified
README updated
no secrets committed
no unnecessary generated bulk data committed
```
