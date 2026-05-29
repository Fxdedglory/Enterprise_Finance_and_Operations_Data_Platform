# Project Tree

```text
Enterprise_Finance_and_Operations_Data_Platform/
|-- app/
|   |-- backend/
|   |   |-- __init__.py
|   |   |-- config.py
|   |   |-- storage.py
|   |   `-- main.py
|   |-- frontend/
|   |   |-- src/
|   |   |   |-- App.jsx
|   |   |   |-- main.jsx
|   |   |   `-- styles.css
|   |   |-- index.html
|   |   |-- package-lock.json
|   |   `-- package.json
|   `-- __init__.py
|-- data/
|   |-- reference/
|   |   `-- sites.csv
|   `-- synthetic/
|       |-- exports/
|       |-- netsuite/
|       `-- sap_hana/
|-- docs/
|   |-- architecture/
|   |-- azure/
|   |   |-- alternate_hosting_options.md
|   |   |-- app_service_deployment_notes.md
|   |   |-- app_service_deployment_package.md
|   |   |-- app_settings_reference.md
|   |   |-- azure_cli_no_provision_checklist.md
|   |   |-- deployment_result.md
|   |   |-- final_azure_deployment_execution_plan.md
|   |   |-- quota_unblock_plan.md
|   |   `-- azure_hosting_plan.md
|   |-- contracts/
|   |-- mappings/
|   `-- runbooks/
|-- scripts/
|   |-- database_persistence.py
|   |-- export_database_batches.py
|   |-- export_source_batches.py
|   |-- generate_incremental_events.py
|   |-- generate_netsuite_finance_data.py
|   |-- generate_sap_operations_data.py
|   |-- generate_seed_data.py
|   |-- generation_service.py
|   |-- init_source_database.py
|   |-- load_seed_data_to_database.py
|   |-- preflight_check.py
|   |-- run_continuous_generation.py
|   |-- start_app_service.py
|   |-- simulator_common.py
|   `-- validate_erp_data.py
|-- sql/
|   |-- sample_queries/
|   `-- source_ddl/
|       |-- netsuite_like_source_ddl.sql
|       |-- postgresql_source_database.sql
|       `-- sap_hana_like_source_ddl.sql
|-- tests/
|   |-- test_backend_api.py
|   |-- test_azure_packaging.py
|   |-- test_continuous_runner.py
|   |-- test_generation_service.py
|   |-- test_seed_generation.py
|   |-- test_storage_abstraction.py
|   `-- test_validation_and_exports.py
|-- logs/
|-- tree/
|-- requirements.txt
|-- .env.example
|-- .github/
|   `-- workflows/
|       `-- platform-ci.yml
|-- .azure/
|   `-- deployment-plan.md
|-- pyproject.toml
`-- README.md
```
