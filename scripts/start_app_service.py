"""Start the ERP simulator API for Azure App Service or local production smoke."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in {None, ""}:
    project_root = Path(__file__).resolve().parents[1]
    sys.path.append(str(project_root))
    packaged_site_packages = project_root / "python_packages" / "lib" / "site-packages"
    if packaged_site_packages.exists():
        sys.path.insert(0, str(packaged_site_packages))

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate imports and print the startup target.")
    args = parser.parse_args()
    if args.check:
        print("startup target: app.backend.main:app")
        return

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(
        "app.backend.main:app",
        host="0.0.0.0",
        port=port,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )


if __name__ == "__main__":
    main()
