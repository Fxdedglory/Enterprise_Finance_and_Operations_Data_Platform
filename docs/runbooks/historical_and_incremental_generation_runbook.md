# Historical And Incremental Generation Runbook

Use local or non-production output roots for scale tests. Do not run large or enterprise profiles on Azure App Service local storage until external storage/database staging is approved.

## Historical Baseline

```powershell
.\.venv\Scripts\python.exe scripts\generate_seed_data.py `
  --output-root data\synthetic `
  --profile demo `
  --seed 42
```

Override dates or scale when needed:

```powershell
.\.venv\Scripts\python.exe scripts\generate_seed_data.py `
  --output-root E:\temp\erp-small `
  --profile small `
  --start-date 2025-07-01 `
  --end-date 2026-05-29 `
  --seed 42
```

## Incremental Batch

When `--business-date` is omitted, the generator uses the day after the latest `source_updated_at`, `updated_at`, or `generated_at` watermark in the existing source files.

```powershell
.\.venv\Scripts\python.exe scripts\generate_incremental_events.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --seed 43 `
  --scale 2
```

## Validation And Export

```powershell
.\.venv\Scripts\python.exe scripts\validate_erp_data.py `
  --output-root data\synthetic `
  --start-date 2026-01-01 `
  --end-date 2026-05-29

.\.venv\Scripts\python.exe scripts\export_source_batches.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --batch-id erp_demo_export
```

## Guardrails

- Do not commit generated CSV/JSON/export data.
- Use `demo` or `small` for Azure App Service CSV mode.
- Use `medium` only after timing and storage checks.
- Treat `large` and `enterprise` as planned controlled batches requiring external storage and rollback planning.
