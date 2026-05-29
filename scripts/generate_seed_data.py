"""Generate a complete simulator seed dataset."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.generate_netsuite_finance_data import generate_netsuite  # noqa: E402
from scripts.generate_sap_operations_data import generate_sap  # noqa: E402
from scripts.simulator_common import SITES, utc_now, write_csv  # noqa: E402


def generate_seed_data(output_root: Path, seed: int = 42, scale: int = 1) -> dict[str, dict[str, int]]:
    output_root.mkdir(parents=True, exist_ok=True)
    counts = {
        "netsuite": generate_netsuite(output_root, seed=seed, scale=scale),
        "sap_hana": generate_sap(output_root, seed=seed, scale=scale),
    }

    control_dir = output_root / "simulator_control"
    run = {
        "generation_run_id": f"seed-{seed}-{scale}",
        "generation_type": "seed",
        "status": "succeeded",
        "seed": str(seed),
        "scale": str(scale),
        "started_at": utc_now(),
        "finished_at": utc_now(),
        "row_count": str(sum(sum(system.values()) for system in counts.values())),
    }
    write_csv(control_dir / "generation_runs.csv", [run])
    write_csv(control_dir / "sites.csv", SITES)

    manifest = {
        "generation_run_id": run["generation_run_id"],
        "generated_at": run["finished_at"],
        "seed": seed,
        "scale": scale,
        "source_systems": counts,
    }
    (control_dir / "seed_manifest.json").write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8",
    )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=int, default=1)
    args = parser.parse_args()

    counts = generate_seed_data(args.output_root, seed=args.seed, scale=args.scale)
    for source_system, tables in counts.items():
        total = sum(tables.values())
        print(f"{source_system}: {len(tables)} tables, {total} rows")


if __name__ == "__main__":
    main()
