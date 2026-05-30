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

## ADLS Gen2 Upload

Azure App Service uses managed identity for uploads. Storage account keys are intentionally unsupported by the upload script.

Required app settings:

```text
DATA_LAKE_ACCOUNT_NAME=stteemailslakewcus
DATA_LAKE_CONTAINER=datalake
DATA_LAKE_AUTH_MODE=managed_identity
DATA_LAKE_BASE_PATH=bronze
```

Dry-run locally:

```powershell
.\.venv\Scripts\python.exe scripts\upload_parquet_lake_to_adls.py `
  --lake-root $lakeRoot `
  --source-system erp `
  --batch-id erp_demo_parquet `
  --account-name stteemailslakewcus `
  --dry-run
```

Upload from Azure App Service after a local lake batch exists on the app filesystem:

```powershell
python scripts/upload_parquet_lake_to_adls.py \
  --lake-root /home/site/wwwroot/data/datalake \
  --source-system erp \
  --batch-id <batch_id>
```

The script uploads the existing lake layout unchanged:

- `bronze/...`
- `manifests/...`
- `_schemas/...`

`--delete-local-after-upload` is available but defaults to false.

## Troubleshooting

- `pyarrow is required`: install dependencies from `requirements.txt`.
- `No manifest files found`: confirm `--lake-root`, `--source-system`, and `--batch-id`.
- `Export batch not found`: use `--input-mode source` or provide a real batch path.
- Row count mismatch: delete the local smoke-test lake output and rerun the export.
- Upload permission failure: confirm the App Service managed identity has `Storage Blob Data Contributor` on the `datalake` container scope.
