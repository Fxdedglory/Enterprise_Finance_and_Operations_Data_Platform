"""Generate a complete simulator seed dataset."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.data_scale_profiles import profile_as_dict, resolve_profile  # noqa: E402
from scripts.generate_netsuite_finance_data import generate_netsuite  # noqa: E402
from scripts.generate_sap_operations_data import generate_sap  # noqa: E402
from scripts.historical_date_semantics import apply_historical_date_semantics  # noqa: E402
from scripts.simulator_common import SITES, read_csv, utc_now, write_csv, write_json  # noqa: E402


def _timestamp_for_day(value: date, hour: int = 9) -> str:
    return datetime.combine(value, datetime.min.time(), tzinfo=UTC).replace(hour=hour).isoformat().replace("+00:00", "Z")


def _apply_historical_metadata(output_root: Path, start_date: date, end_date: date, seed: int, batch_id: str) -> None:
    """Spread source metadata across the requested historical range."""
    if end_date < start_date:
        raise ValueError("--end-date must be on or after --start-date.")

    total_days = max((end_date - start_date).days, 1)
    for domain in ["netsuite", "sap_hana"]:
        for csv_file in sorted((output_root / domain).glob("*.csv")):
            rows = read_csv(csv_file)
            if not rows:
                continue
            table_bias = sum(ord(ch) for ch in csv_file.stem) + seed
            source_seen: dict[str, int] = {}
            for idx, row in enumerate(rows):
                created_offset = min(total_days, int(((idx + table_bias) % len(rows)) / max(len(rows) - 1, 1) * total_days))
                created_date = start_date + timedelta(days=created_offset)
                updated_lag = min(total_days - created_offset, (idx + table_bias) % 45)
                updated_date = min(end_date, created_date + timedelta(days=updated_lag))
                created_at = _timestamp_for_day(created_date, hour=8 + (idx % 4))
                updated_at = _timestamp_for_day(updated_date, hour=12 + (idx % 6))
                row["created_at"] = created_at
                row["updated_at"] = updated_at
                row["source_created_at"] = created_at
                row["source_updated_at"] = updated_at
                row["extracted_at"] = _timestamp_for_day(end_date, hour=18)
                row["generated_at"] = row["extracted_at"]
                row["ingestion_batch_id"] = batch_id
                row["extraction_batch_id"] = batch_id
                source_id = row.get("source_record_id") or row.get("source_primary_key") or f"{csv_file.stem}-{idx + 1}"
                source_seen[source_id] = source_seen.get(source_id, 0) + 1
                row["source_record_id"] = source_id if source_seen[source_id] == 1 else f"{source_id}#{source_seen[source_id]}"
            write_csv(csv_file, rows, list(rows[0].keys()))


def generate_seed_data(
    output_root: Path,
    seed: int = 42,
    scale: int | None = 1,
    profile: str = "demo",
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, dict[str, int]]:
    resolved = resolve_profile(profile, scale_override=scale, start_date_override=start_date, end_date_override=end_date)
    output_root.mkdir(parents=True, exist_ok=True)
    counts = {
        "netsuite": generate_netsuite(output_root, seed=seed, scale=resolved.scale),
        "sap_hana": generate_sap(output_root, seed=seed, scale=resolved.scale),
    }

    control_dir = output_root / "simulator_control"
    generation_run_id = f"historical-{resolved.name}-{seed}-{resolved.scale}"
    _apply_historical_metadata(output_root, resolved.start_date, resolved.end_date, seed, generation_run_id)
    semantics_manifest = apply_historical_date_semantics(
        output_root,
        resolved.start_date,
        resolved.end_date,
        generation_run_id,
    )
    run = {
        "generation_run_id": generation_run_id,
        "generation_type": "historical_baseline",
        "status": "succeeded",
        "seed": str(seed),
        "scale": str(resolved.scale),
        "profile": resolved.name,
        "start_date": resolved.start_date.isoformat(),
        "end_date": resolved.end_date.isoformat(),
        "started_at": utc_now(),
        "finished_at": utc_now(),
        "row_count": str(sum(sum(system.values()) for system in counts.values())),
    }
    write_csv(control_dir / "sites.csv", SITES)

    manifest = {
        "generation_run_id": run["generation_run_id"],
        "generated_at": run["finished_at"],
        "seed": seed,
        "scale": resolved.scale,
        "profile": profile_as_dict(resolved),
        "source_systems": counts,
        "historical_semantics": {
            "manifest_path": str(output_root / "simulator_control" / "historical_semantics_manifest.json"),
            "table_count": len(semantics_manifest["tables"]),
        },
    }
    write_json(control_dir / "seed_manifest.json", manifest)
    write_json(control_dir / "historical_profile.json", manifest)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=int, default=None)
    parser.add_argument("--profile", choices=["demo", "small", "medium", "large", "enterprise"], default="demo")
    parser.add_argument("--start-date", default=None)
    parser.add_argument("--end-date", default=None)
    args = parser.parse_args()

    counts = generate_seed_data(
        args.output_root,
        seed=args.seed,
        scale=args.scale,
        profile=args.profile,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    for source_system, tables in counts.items():
        total = sum(tables.values())
        print(f"{source_system}: {len(tables)} tables, {total} rows")


if __name__ == "__main__":
    main()
