# dbt Deployment Steps

1. Create or update Snowflake databases, schemas, warehouses, and roles using `scripts/snowflake_setup.sql`.
2. Copy `.env.example` to `.env` and set Snowflake credentials.
3. Generate local source extracts with `python scripts/generate_synthetic_sources.py --output-root data/source`.
4. Run dlt ingestion for required sources.
5. From `dbt/`, run `dbt debug`, `dbt source freshness`, and `dbt build`.
6. Review failures before refreshing Power BI.
7. Generate dbt docs with `dbt docs generate` and publish the `target/` docs artifact through the internal documentation channel.

