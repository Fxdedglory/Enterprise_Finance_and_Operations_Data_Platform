"""Initialize the optional PostgreSQL source database for the ERP simulator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.database_persistence import initialize_source_database  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None)
    args = parser.parse_args()

    initialize_source_database(args.database_url)
    print("PostgreSQL source database initialized.")


if __name__ == "__main__":
    main()
