from __future__ import annotations

from pathlib import Path


def test_required_project_artifacts_exist() -> None:
    required = [
        "README.md",
        "docker-compose.yml",
        "scripts/snowflake_setup.sql",
        "dbt/dbt_project.yml",
        "dbt/models/staging/sources.yml",
        "airflow/dags/dag_erp_ingestion.py",
        "dashboards/powerbi/measures.dax",
    ]
    for path in required:
        assert Path(path).exists(), path


def test_dbt_layers_are_present() -> None:
    assert Path("dbt/models/staging").exists()
    assert Path("dbt/models/silver").exists()
    assert Path("dbt/models/gold").exists()

