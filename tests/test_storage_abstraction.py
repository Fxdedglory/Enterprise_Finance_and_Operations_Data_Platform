from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import create_engine, text

from app.backend.storage import CsvSourceStore, DatabaseSourceStore, create_source_store
from scripts.simulator_common import write_csv


def test_csv_store_reads_counts_and_samples(tmp_path: Path) -> None:
    write_csv(
        tmp_path / "netsuite" / "invoices.csv",
        [
            {
                "invoice_id": "INV-1",
                "source_primary_key": "INV-1",
                "subtotal_amount": "100.00",
            }
        ],
    )
    store = CsvSourceStore(tmp_path)

    assert store.health_check()["status"] == "ok"
    assert store.table_exists("netsuite", "invoices")
    assert store.row_counts("netsuite") == {"invoices": 1}
    assert store.read_table("netsuite", "invoices", limit=1)[0]["invoice_id"] == "INV-1"


def test_database_store_reads_source_records_without_external_database() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                create table source_records (
                    source_namespace text not null,
                    source_table text not null,
                    source_primary_key text not null,
                    payload text not null
                )
                """
            )
        )
        connection.execute(
            text(
                """
                insert into source_records (
                    source_namespace,
                    source_table,
                    source_primary_key,
                    payload
                )
                values (
                    'sap_hana',
                    'production_orders',
                    'POPR-1',
                    :payload
                )
                """
            ),
            {
                "payload": json.dumps(
                    {
                        "production_order_id": "POPR-1",
                        "order_status": "Closed",
                        "source_primary_key": "POPR-1",
                    }
                )
            },
        )

    store = DatabaseSourceStore("", engine=engine, source_schema="")

    assert store.health_check()["status"] == "ok"
    assert store.table_exists("sap_hana", "production_orders")
    assert store.row_counts("sap_hana") == {"production_orders": 1}
    assert store.read_table("sap_hana", "production_orders", limit=1)[0]["order_status"] == "Closed"


def test_create_source_store_rejects_unimplemented_azure_sql() -> None:
    try:
        create_source_store("azure_sql", Path("data/synthetic"), "")
    except ValueError as exc:
        assert "PostgreSQL is implemented first" in str(exc)
    else:
        raise AssertionError("azure_sql should not be enabled as an implemented backend yet")
