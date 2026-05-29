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
|   |-- contracts/
|   |-- mappings/
|   `-- runbooks/
|-- scripts/
|   |-- export_source_batches.py
|   |-- generate_incremental_events.py
|   |-- generate_netsuite_finance_data.py
|   |-- generate_sap_operations_data.py
|   |-- generate_seed_data.py
|   |-- generation_service.py
|   |-- run_continuous_generation.py
|   |-- simulator_common.py
|   `-- validate_erp_data.py
|-- sql/
|   |-- sample_queries/
|   `-- source_ddl/
|-- tests/
|   |-- test_backend_api.py
|   |-- test_generation_service.py
|   |-- test_seed_generation.py
|   `-- test_validation_and_exports.py
|-- logs/
|-- tree/
|-- requirements.txt
|-- .azure/
|   `-- deployment-plan.md
|-- pyproject.toml
`-- README.md
```
