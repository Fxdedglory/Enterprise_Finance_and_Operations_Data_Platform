# Observability Contract

This ERP simulator exposes a standard read-only monitoring surface for the future teemails Monitoring App. The endpoints are intentionally safe for operational polling and do not expose secrets, raw connection strings, tokens, generated CSV payloads, or local environment values.

## Standard Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /api/monitoring/health` | App, environment, build, storage, database applicability, and uptime status. |
| `GET /api/monitoring/source-freshness` | Latest generation, validation, export, source systems, and table freshness summary. |
| `GET /api/monitoring/validation` | Latest validation status, counts, and summarized issues. |
| `GET /api/monitoring/export-manifest` | Latest export batch id, generated timestamp, file/table count, and row count. |
| `GET /api/monitoring/run-history` | Recent generation, validation, and export run summaries. |
| `GET /api/monitoring/security-events` | Schema-compatible placeholder for future app security events. |
| `GET /api/monitoring/user-access` | Schema-compatible placeholder for future login/session events. |

## Contract Notes

- `app_name` is `erp-simulator`.
- `source_systems` are NetSuite-like ERP and SAP HANA-like operations data.
- `stale_threshold_minutes` defaults to 1440 minutes for the portfolio simulator.
- Export manifests omit raw local secrets and summarize tables/checksums only.
- Security and user-access endpoints currently return empty `events` arrays with schema fields for future Entra ID or application audit integration.

## Monitoring App Expectations

The Monitoring App should treat these endpoints as read-only. Mutating simulator endpoints still require explicit confirmation and are not part of this contract.
