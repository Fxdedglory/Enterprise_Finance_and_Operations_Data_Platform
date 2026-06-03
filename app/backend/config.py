"""Environment-driven configuration for the ERP simulator API."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _split_csv(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _bool_env(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    simulator_env: str
    app_version: str
    build_sha: str
    data_root: Path
    export_root: Path
    default_seed: int
    continuous_interval_seconds: int
    min_continuous_interval_seconds: int
    max_continuous_cycles: int
    allow_infinite_continuous: bool
    scheduled_generation_enabled: bool
    scheduled_generation_interval_seconds: int
    scheduled_generation_run_on_startup: bool
    cors_origins: list[str]
    storage_backend: str
    database_url: str
    serve_frontend: bool
    frontend_dist: Path
    appinsights_connection_string: str
    azure_storage_connection_string: str

    @property
    def is_database_configured(self) -> bool:
        return bool(self.database_url)

    @property
    def is_azure_storage_configured(self) -> bool:
        return bool(self.azure_storage_connection_string)

    @property
    def is_appinsights_configured(self) -> bool:
        return bool(self.appinsights_connection_string)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    data_root = Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic"))
    export_root = Path(os.getenv("SIMULATOR_EXPORT_ROOT", str(data_root / "exports")))
    return Settings(
        simulator_env=os.getenv("SIMULATOR_ENV", "local"),
        app_version=os.getenv("SIMULATOR_APP_VERSION", "0.1.0"),
        build_sha=os.getenv("SIMULATOR_BUILD_SHA", os.getenv("WEBSITE_DEPLOYMENT_ID", "local")),
        data_root=data_root,
        export_root=export_root,
        default_seed=int(os.getenv("SIMULATOR_DEFAULT_SEED", "42")),
        continuous_interval_seconds=int(os.getenv("SIMULATOR_CONTINUOUS_INTERVAL_SECONDS", "60")),
        min_continuous_interval_seconds=int(os.getenv("SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS", "5")),
        max_continuous_cycles=int(os.getenv("SIMULATOR_MAX_CONTINUOUS_CYCLES", "96")),
        allow_infinite_continuous=_bool_env(os.getenv("SIMULATOR_ALLOW_INFINITE_CONTINUOUS", "false")),
        scheduled_generation_enabled=_bool_env(os.getenv("SIMULATOR_SCHEDULED_GENERATION_ENABLED", "false")),
        scheduled_generation_interval_seconds=int(os.getenv("SIMULATOR_SCHEDULED_GENERATION_INTERVAL_SECONDS", "3600")),
        scheduled_generation_run_on_startup=_bool_env(os.getenv("SIMULATOR_SCHEDULED_GENERATION_RUN_ON_STARTUP", "false")),
        cors_origins=_split_csv(
            os.getenv(
                "SIMULATOR_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            )
        ),
        storage_backend=os.getenv("SIMULATOR_STORAGE_BACKEND", "csv").lower(),
        database_url=os.getenv("SIMULATOR_DATABASE_URL", ""),
        serve_frontend=_bool_env(os.getenv("SIMULATOR_SERVE_FRONTEND", "true")),
        frontend_dist=Path(os.getenv("SIMULATOR_FRONTEND_DIST", "app/frontend/dist")),
        appinsights_connection_string=os.getenv("APPINSIGHTS_CONNECTION_STRING", ""),
        azure_storage_connection_string=os.getenv("AZURE_STORAGE_CONNECTION_STRING", ""),
    )
