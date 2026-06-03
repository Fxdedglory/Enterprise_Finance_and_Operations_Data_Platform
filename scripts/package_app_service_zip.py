"""Create a Linux-friendly Azure App Service deployment zip.

The helper packages tracked source files plus the ignored Vite production build
using forward-slash archive names. That avoids Windows backslash entries that
can deploy poorly onto Linux App Service file systems.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_PARTS = {
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "node_modules",
    ".vite",
    "build",
    "logs",
    "backups",
}

EXCLUDED_SUFFIXES = {
    ".db",
    ".key",
    ".local",
    ".p12",
    ".p8",
    ".parquet",
    ".pem",
    ".pfx",
    ".sqlite",
    ".sqlite3",
    ".zip",
}

EXCLUDED_NAMES = {
    ".env",
    "local.settings.json",
}


def _run_git_ls_files(repo_root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=False,
    )
    return [Path(item.decode("utf-8")) for item in result.stdout.split(b"\0") if item]


def _is_secret_env_file(relative_path: Path) -> bool:
    name = relative_path.name
    return name.startswith(".env.") and name != ".env.example"


def should_include(relative_path: Path) -> bool:
    parts = set(relative_path.parts)
    if parts & EXCLUDED_PARTS:
        return False
    if relative_path.name in EXCLUDED_NAMES or _is_secret_env_file(relative_path):
        return False
    if relative_path.suffix.lower() in EXCLUDED_SUFFIXES:
        return False
    return True


def _iter_files_under(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    if not path.exists():
        return []
    return [candidate for candidate in path.rglob("*") if candidate.is_file()]


def _normalize_arcname(relative_path: Path) -> str:
    arcname = relative_path.as_posix()
    if arcname.startswith("../") or arcname == ".." or Path(arcname).is_absolute():
        raise ValueError(f"Unsafe archive path: {arcname}")
    return arcname


def collect_package_files(
    repo_root: Path,
    *,
    tracked_paths: list[Path] | None = None,
    include_frontend_dist: bool = True,
    extra_paths: list[Path] | None = None,
) -> list[Path]:
    candidates = tracked_paths if tracked_paths is not None else _run_git_ls_files(repo_root)

    files: dict[str, Path] = {}
    for relative_path in candidates:
        if should_include(relative_path):
            absolute_path = repo_root / relative_path
            if absolute_path.is_file():
                files[_normalize_arcname(relative_path)] = relative_path

    if include_frontend_dist:
        dist_root = repo_root / "app" / "frontend" / "dist"
        for absolute_path in _iter_files_under(dist_root):
            relative_path = absolute_path.relative_to(repo_root)
            if should_include(relative_path):
                files[_normalize_arcname(relative_path)] = relative_path

    for extra_path in extra_paths or []:
        absolute_extra = (repo_root / extra_path).resolve()
        try:
            absolute_extra.relative_to(repo_root.resolve())
        except ValueError as exc:
            raise ValueError(f"Extra path is outside repo root: {extra_path}") from exc
        for absolute_path in _iter_files_under(absolute_extra):
            relative_path = absolute_path.relative_to(repo_root)
            if should_include(relative_path):
                files[_normalize_arcname(relative_path)] = relative_path

    return [files[name] for name in sorted(files)]


def create_package(
    repo_root: Path,
    output_path: Path,
    *,
    tracked_paths: list[Path] | None = None,
    include_frontend_dist: bool = True,
    extra_paths: list[Path] | None = None,
) -> tuple[int, int]:
    package_files = collect_package_files(
        repo_root,
        tracked_paths=tracked_paths,
        include_frontend_dist=include_frontend_dist,
        extra_paths=extra_paths,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total_bytes = 0
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative_path in package_files:
            absolute_path = repo_root / relative_path
            total_bytes += absolute_path.stat().st_size
            archive.write(absolute_path, _normalize_arcname(relative_path))

    return len(package_files), total_bytes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "build" / "erp-app-service.zip",
        help="Deployment zip path.",
    )
    parser.add_argument(
        "--no-frontend-dist",
        action="store_true",
        help="Do not include the ignored app/frontend/dist build output.",
    )
    parser.add_argument(
        "--extra-path",
        action="append",
        default=[],
        type=Path,
        help="Additional ignored path to include after safety filtering.",
    )
    args = parser.parse_args()

    count, total_bytes = create_package(
        REPO_ROOT,
        args.output,
        include_frontend_dist=not args.no_frontend_dist,
        extra_paths=args.extra_path,
    )
    print(f"created {args.output} with {count} files ({total_bytes} source bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
