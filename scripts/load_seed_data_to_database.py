"""Load generated seed CSV data into the optional PostgreSQL source database."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.database_persistence import load_seed_data_to_database  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--data-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--generate-first", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--truncate", action="store_true")
    args = parser.parse_args()

    result = load_seed_data_to_database(
        args.data_root,
        database_url=args.database_url,
        generate_first=args.generate_first,
        seed=args.seed,
        scale=args.scale,
        truncate=args.truncate,
    )
    print(
        "database load: "
        f"{result['status']} {result['source_table_count']} tables {result['row_count']} rows"
    )


if __name__ == "__main__":
    main()
