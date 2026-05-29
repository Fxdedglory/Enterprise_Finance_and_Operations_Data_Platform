-- PostgreSQL source persistence schema for the ERP simulator.
-- This keeps CSV exports as the interchange format while adding a durable
-- database-backed source-record ledger for Azure Database for PostgreSQL.

create schema if not exists simulator_source;

create table if not exists simulator_source.source_records (
    source_record_id bigint generated always as identity primary key,
    source_namespace text not null,
    source_system text not null,
    source_table text not null,
    source_primary_key text not null,
    source_record_hash text,
    ingestion_batch_id text,
    extracted_at timestamptz,
    created_at timestamptz,
    updated_at timestamptz,
    is_deleted boolean not null default false,
    deleted_at timestamptz,
    payload jsonb not null,
    loaded_at timestamptz not null default now(),
    constraint source_records_source_namespace_chk
        check (source_namespace in ('netsuite', 'sap_hana', 'simulator_control')),
    constraint source_records_business_key_uk
        unique (source_namespace, source_table, source_primary_key)
);

create index if not exists source_records_table_idx
    on simulator_source.source_records (source_namespace, source_table);

create index if not exists source_records_watermark_idx
    on simulator_source.source_records (source_namespace, source_table, updated_at);

create index if not exists source_records_batch_idx
    on simulator_source.source_records (ingestion_batch_id);

create index if not exists source_records_payload_gin_idx
    on simulator_source.source_records using gin (payload);

create table if not exists simulator_source.generation_runs (
    generation_run_id text primary key,
    generation_type text not null,
    status text not null,
    seed text,
    scale text,
    business_date date,
    started_at timestamptz,
    finished_at timestamptz,
    duration_seconds numeric(18, 3),
    row_count bigint,
    validation_status text,
    validation_issue_count integer,
    output_root text,
    export_root text,
    batch_path text,
    message text,
    loaded_at timestamptz not null default now()
);

create table if not exists simulator_source.validation_results (
    validation_result_id bigint generated always as identity primary key,
    checked_at timestamptz not null,
    status text not null,
    issue_count integer not null,
    issues jsonb not null default '[]'::jsonb,
    loaded_at timestamptz not null default now()
);

create table if not exists simulator_source.database_load_runs (
    database_load_run_id bigint generated always as identity primary key,
    source_batch_id text,
    data_root text not null,
    started_at timestamptz not null,
    finished_at timestamptz,
    status text not null,
    source_table_count integer not null default 0,
    row_count bigint not null default 0,
    message text
);

create table if not exists simulator_source.export_manifests (
    batch_id text primary key,
    extraction_batch_id text not null,
    generated_at timestamptz not null,
    export_root text not null,
    manifest jsonb not null,
    loaded_at timestamptz not null default now()
);
