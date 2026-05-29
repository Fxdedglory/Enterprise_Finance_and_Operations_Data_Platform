"""Export source records from the optional PostgreSQL database into batch files."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.database_persistence import export_database_source_batches  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None)
    parser.add_argument(
        "--export-root",
        type=Path,
        default=Path(os.getenv("SIMULATOR_EXPORT_ROOT", "data/synthetic/exports")),
    )
    parser.add_argument("--batch-id")
    args = parser.parse_args()

    batch_root = export_database_source_batches(
        args.export_root,
        database_url=args.database_url,
        batch_id=args.batch_id,
    )
    print(f"database export batch: {batch_root}")


if __name__ == "__main__":
    main()
