"""Data scale profile definitions for ERP simulator generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DataScaleProfile:
    name: str
    scale: int
    start_date: date
    end_date: date
    expected_rows: str
    runtime_estimate: str
    storage_estimate: str
    export_estimate: str
    azure_suitability: str
    snowflake_suitability: str
    powerbi_suitability: str
    notes: str


DATA_SCALE_PROFILES: dict[str, DataScaleProfile] = {
    "demo": DataScaleProfile(
        name="demo",
        scale=1,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 5, 29),
        expected_rows="~1K-3K ERP source rows",
        runtime_estimate="<1 minute locally",
        storage_estimate="<25 MB CSV",
        export_estimate="<25 MB per full export",
        azure_suitability="Safe for Azure App Service local CSV storage.",
        snowflake_suitability="Good for connector smoke tests and schema validation.",
        powerbi_suitability="Good for dashboard wireframes, not trend-heavy analytics.",
        notes="Default portfolio/demo profile.",
    ),
    "small": DataScaleProfile(
        name="small",
        scale=3,
        start_date=date(2025, 7, 1),
        end_date=date(2026, 5, 29),
        expected_rows="~5K-15K ERP source rows",
        runtime_estimate="1-3 minutes locally",
        storage_estimate="<100 MB CSV",
        export_estimate="<100 MB per full export",
        azure_suitability="Feasible for App Service local CSV when monitored.",
        snowflake_suitability="Useful for incremental-load and freshness demos.",
        powerbi_suitability="Useful for basic trend and variance visuals.",
        notes="Recommended first Azure historical baseline after demo validation.",
    ),
    "medium": DataScaleProfile(
        name="medium",
        scale=20,
        start_date=date(2024, 1, 1),
        end_date=date(2026, 5, 29),
        expected_rows="~50K-150K ERP source rows",
        runtime_estimate="Several minutes locally; dry-run before Azure.",
        storage_estimate="Hundreds of MB CSV",
        export_estimate="Hundreds of MB per full export",
        azure_suitability="Use cautiously on App Service; prefer external storage for exports.",
        snowflake_suitability="Good for ingestion throughput and dbt L1/L2 rehearsal.",
        powerbi_suitability="Good for meaningful operating trends.",
        notes="First profile where export and storage placement matter.",
    ),
    "large": DataScaleProfile(
        name="large",
        scale=100,
        start_date=date(2021, 1, 1),
        end_date=date(2026, 5, 29),
        expected_rows="~250K-750K ERP source rows",
        runtime_estimate="Long local run; use dedicated workspace.",
        storage_estimate="GB-class CSV possible",
        export_estimate="GB-class full exports possible",
        azure_suitability="Not recommended for App Service local storage.",
        snowflake_suitability="Good for performance, partitioning, and history demos.",
        powerbi_suitability="Good after Snowflake/dbt aggregation.",
        notes="Use object storage or database-backed export staging.",
    ),
    "enterprise": DataScaleProfile(
        name="enterprise",
        scale=500,
        start_date=date(2019, 1, 1),
        end_date=date(2026, 5, 29),
        expected_rows="Target: 10K customers, 2K vendors, 50K items, 500K+ transactions, 1M+ lines",
        runtime_estimate="Planned long-running batch; do not run casually.",
        storage_estimate="Multi-GB generated/export data",
        export_estimate="Multi-GB full exports",
        azure_suitability="Requires external storage and likely PostgreSQL/object storage.",
        snowflake_suitability="Enterprise-scale ingestion and EDW rehearsal.",
        powerbi_suitability="Use only through aggregated marts.",
        notes="Planning profile; run only after storage/cost controls are approved.",
    ),
}


def resolve_profile(
    profile: str,
    *,
    scale_override: int | None = None,
    start_date_override: str | None = None,
    end_date_override: str | None = None,
) -> DataScaleProfile:
    key = profile.lower().strip()
    if key not in DATA_SCALE_PROFILES:
        valid = ", ".join(sorted(DATA_SCALE_PROFILES))
        raise ValueError(f"Unknown data scale profile {profile!r}. Valid profiles: {valid}.")
    base = DATA_SCALE_PROFILES[key]
    return DataScaleProfile(
        name=base.name,
        scale=scale_override or base.scale,
        start_date=date.fromisoformat(start_date_override) if start_date_override else base.start_date,
        end_date=date.fromisoformat(end_date_override) if end_date_override else base.end_date,
        expected_rows=base.expected_rows,
        runtime_estimate=base.runtime_estimate,
        storage_estimate=base.storage_estimate,
        export_estimate=base.export_estimate,
        azure_suitability=base.azure_suitability,
        snowflake_suitability=base.snowflake_suitability,
        powerbi_suitability=base.powerbi_suitability,
        notes=base.notes,
    )


def profile_as_dict(profile: DataScaleProfile) -> dict[str, str | int]:
    return {
        "profile": profile.name,
        "scale": profile.scale,
        "start_date": profile.start_date.isoformat(),
        "end_date": profile.end_date.isoformat(),
        "expected_rows": profile.expected_rows,
        "runtime_estimate": profile.runtime_estimate,
        "storage_estimate": profile.storage_estimate,
        "export_estimate": profile.export_estimate,
        "azure_suitability": profile.azure_suitability,
        "snowflake_suitability": profile.snowflake_suitability,
        "powerbi_suitability": profile.powerbi_suitability,
        "notes": profile.notes,
    }
