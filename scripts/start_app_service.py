"""Start the ERP simulator API for Azure App Service or local production smoke."""

from __future__ import annotations

import argparse
import os
import site
import sys
from pathlib import Path

if __package__ in {None, ""}:
    project_root = Path(__file__).resolve().parents[1]
    sys.path.append(str(project_root))

    python_version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    packaged_site_packages = [
        project_root / "python_packages" / "lib" / "site-packages",
        project_root / ".python_packages" / "lib" / "site-packages",
        project_root / "antenv" / "lib" / python_version / "site-packages",
        project_root / "antenv" / "lib64" / python_version / "site-packages",
    ]
    for dependency_path in packaged_site_packages:
        if dependency_path.exists():
            site.addsitedir(str(dependency_path))
            sys.path.insert(0, str(dependency_path))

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
