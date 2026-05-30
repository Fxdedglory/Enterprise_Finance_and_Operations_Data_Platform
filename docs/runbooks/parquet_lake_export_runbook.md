# ERP Parquet Lake Export Runbook

## Local Setup

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`pyarrow` is required for Parquet read/write support. The preferred compression is Snappy. If the local environment cannot write Snappy-compressed Parquet, rerun with `--compression zstd` or `--compression none` and document the fallback.

## Demo Smoke Export

```powershell
$sourceRoot = "E:\temp\erp-parquet-src"
$lakeRoot = "E:\temp\erp-parquet-lake"

Remove-Item -Recurse -Force $sourceRoot,$lakeRoot -ErrorAction SilentlyContinue

.\.venv\Scripts\python.exe scripts\generate_seed_data.py `
  --output-root $sourceRoot `
  --profile demo `
  --seed 42

.\.venv\Scripts\python.exe scripts\export_to_parquet_lake.py `
  --output-root $sourceRoot `
  --lake-root $lakeRoot `
  --batch-id erp_demo_parquet `
  --source-system erp

.\.venv\Scripts\python.exe scripts\validate_parquet_lake.py `
  --lake-root $lakeRoot `
  --source-system erp `
  --batch-id erp_demo_parquet
```

## Existing CSV Export Batch

```powershell
.\.venv\Scripts\python.exe scripts\export_to_parquet_lake.py `
  --output-root data\synthetic `
  --export-root data\synthetic\exports `
  --batch-id <existing_batch_id> `
  --input-mode batch `
  --lake-root data\datalake `
  --source-system erp
```

## Expected Result

The command writes:

- partitioned bronze Parquet files
- one manifest JSON per batch
- one schema JSON per table

The exporter does not delete or mutate source CSV files.

## Troubleshooting

- `pyarrow is required`: install dependencies from `requirements.txt`.
- `No manifest files found`: confirm `--lake-root`, `--source-system`, and `--batch-id`.
- `Export batch not found`: use `--input-mode source` or provide a real batch path.
- Row count mismatch: delete the local smoke-test lake output and rerun the export.
