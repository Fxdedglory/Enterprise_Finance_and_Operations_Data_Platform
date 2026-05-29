# Monitoring Endpoint Runbook

Use these checks after local startup or Azure deployment.

## Local Checks

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/health
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/source-freshness
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/validation
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/export-manifest
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/run-history
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/security-events
Invoke-RestMethod http://127.0.0.1:8000/api/monitoring/user-access
```

## Production Route Checks

```powershell
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/health
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/source-freshness
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/validation
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/export-manifest
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/run-history
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/security-events
Invoke-RestMethod https://teemails.com/ERP/api/monitoring/user-access
```

## Expected Results

- Every endpoint returns HTTP 200.
- `health.status` should be `ok` unless storage/database mode is degraded.
- `source-freshness.freshness_status` should be `ok` after seed/export.
- `validation.latest_validation_status` should be `passed` after validation.
- `export-manifest.export_status` should be `ok` after an export batch exists.
- Security and user access endpoints may return empty arrays until authentication telemetry is implemented.

## Safety

Do not put database URLs, storage connection strings, secrets, tokens, passwords, or local `.env` content in monitoring responses.
