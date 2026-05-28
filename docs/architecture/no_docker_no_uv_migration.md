# No Docker / No uv Migration

Status: completed for the simulator scaffold. Docker and uv assets have been removed.

## Constraints

This repo should not use:

```text
Docker
Docker Compose
uv
Kubernetes
AKS
Helm
container deployment configs
```

Preferred local setup:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Removed Docker Usage

Removed files:

```text
docker-compose.yml
docker/airflow/Dockerfile
docker/airflow/requirements.txt
```

Current references:

- README local Airflow startup instructions.
- Airflow troubleshooting SOP.
- Pipeline restart SOP.
- Project structure tests.
- Validation script requiring `docker-compose.yml`.

## Removed uv Usage

Removed files and references:

```text
uv.lock
pyproject.toml
.github/workflows/platform-ci.yml
README.md
```

Current references:

- README setup and validation commands.
- GitHub Actions CI.
- Lockfile dependency management.

## Migration Target

Use plain Python packaging for the simulator:

```text
requirements.txt
.env.example
app/backend/
app/frontend/
scripts/
tests/
```

Recommended initial Python dependencies after implementation starts:

```text
fastapi
uvicorn
sqlalchemy
alembic
pydantic
python-dotenv
faker
pandas
pytest
ruff
```

If the frontend is a Node-based app, keep it under `app/frontend` with its own package manager metadata. Do not add Docker.

## Local Development Commands

Future commands should look like:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/generate_seed_data.py --seed 42
python scripts/validate_erp_data.py
python -m pytest
```

Backend dev server:

```powershell
uvicorn app.backend.main:app --reload
```

Frontend dev server depends on the frontend framework selected during implementation.

## GitHub Actions Replacement

Replace uv-based CI with:

```text
checkout
setup-python
pip install -r requirements.txt
python scripts/validate_erp_data.py --check-only
python -m pytest
ruff check .
secret scan
generated data size check
```

Do not run dbt parse, Snowflake setup, Docker Compose, or Airflow checks in this repo.

## Azure Hosting Consequence

Use Azure App Service with a Python startup command instead of containers:

```text
gunicorn or uvicorn worker startup for backend/API
static frontend build deployed through App Service or Static Web Apps
database connection through environment variables
exports stored locally in dev and in Azure Storage when hosted
```

No AKS, no Helm, no Kubernetes manifests.

## Removal Checklist

```text
[x] Delete docker-compose.yml
[x] Delete docker/
[x] Delete uv.lock
[x] Remove uv commands from README
[x] Remove uv install from GitHub Actions
[x] Replace pyproject dependency source or keep it as tool-neutral metadata
[x] Add requirements.txt
[x] Replace tests that assert Docker/dbt/Airflow exist
[x] Remove Docker and uv implementation references from docs
```
