# ERP Data Scale Profiles

The ERP simulator supports named scale profiles for historical baseline generation and subsequent incremental source batches.

| Profile | Date range | Generator scale | Expected rows | Azure suitability | EDW/BI suitability |
|---|---:|---:|---|---|---|
| `demo` | 2026-01-01 to 2026-05-29 | 1 | ~1K-3K rows | Safe for App Service CSV | Schema and dashboard smoke tests |
| `small` | 2025-07-01 to 2026-05-29 | 3 | ~5K-15K rows | Feasible on App Service CSV | Good for incremental/freshness demos |
| `medium` | 2024-01-01 to 2026-05-29 | 20 | ~50K-150K rows | Use cautiously; prefer external export storage | Snowflake/dbt rehearsal |
| `large` | 2021-01-01 to 2026-05-29 | 100 | ~250K-750K rows | Not recommended for local App Service disk | Performance/history testing |
| `enterprise` | 2019-01-01 to 2026-05-29 | 500 | Target path to 500K+ transactions and 1M+ lines | Requires external storage/database plan | Enterprise EDW rehearsal |

Enterprise target planning:

- 10,000 customers
- 2,000 vendors
- 50,000 items/materials
- 500,000+ transactions
- 1,000,000+ GL/transaction lines

## Generation Modes

Historical baseline generation writes a complete source-system snapshot and distributes `source_created_at`, `source_updated_at`, `generated_at`, and extraction metadata across the configured range. Incremental generation reads existing data, infers the next business date from existing watermarks when not supplied, and creates late-arriving source batches that reference existing customers, orders, plants, materials, and batches.

## EDW Metadata

Generated rows include:

- `source_system`
- `source_table`
- `source_primary_key`
- `source_record_id`
- `created_at`
- `updated_at`
- `source_created_at`
- `source_updated_at`
- `ingestion_batch_id`
- `extraction_batch_id`
- `generated_at`
- `extracted_at`

`source_record_id` is unique per exported table. If an operational key is reused by the simulated source, the EDW-facing source record ID receives a deterministic occurrence suffix without changing the source business key.
