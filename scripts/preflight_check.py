"""Run local pre-Azure deployment readiness checks for the ERP simulator."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MAX_STAGED_FILE_BYTES = 1_000_000

SKIP_DIRS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "build",
    "data/synthetic",
}

FORBIDDEN_FILE_NAMES = {
    ".dockerignore",
    "Dockerfile",
    "docker-compose.yml",
    "compose.yaml",
    "uv.lock",
    "Chart.yaml",
    "helmfile.yaml",
}

FORBIDDEN_DIR_NAMES = {"k8s", "kubernetes", "helm", "charts"}

REQUIRED_BACKEND_FILES = [
    "app/backend/main.py",
    "app/backend/config.py",
    "app/backend/storage.py",
    "requirements.txt",
    "scripts/start_app_service.py",
]

REQUIRED_ENV_VARS = [
    "SIMULATOR_ENV",
    "SIMULATOR_APP_VERSION",
    "SIMULATOR_BUILD_SHA",
    "SIMULATOR_DATA_ROOT",
    "SIMULATOR_EXPORT_ROOT",
    "SIMULATOR_DEFAULT_SEED",
    "SIMULATOR_CONTINUOUS_INTERVAL_SECONDS",
    "SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS",
    "SIMULATOR_MAX_CONTINUOUS_CYCLES",
    "SIMULATOR_ALLOW_INFINITE_CONTINUOUS",
    "SIMULATOR_STORAGE_BACKEND",
    "SIMULATOR_DATABASE_URL",
    "SIMULATOR_CORS_ORIGINS",
    "SIMULATOR_SERVE_FRONTEND",
    "SIMULATOR_FRONTEND_DIST",
    "VITE_API_BASE_URL",
    "APPINSIGHTS_CONNECTION_STRING",
    "AZURE_STORAGE_CONNECTION_STRING",
]

SECRET_ASSIGNMENT = re.compile(
    r"(?im)\b([A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|API_KEY|CONNECTION_STRING|DATABASE_URL)[A-Z0-9_]*)[ \t]*[:=][ \t]*([^#\r\n]*)$"
)
PLACEHOLDER_MARKERS = {
    "<",
    "USER",
    "PASSWORD",
    "CREDENTIAL",
    "HOST",
    "DBNAME",
    "example",
    "optional",
    "your",
    "localhost",
    "127.0.0.1",
}


def git(*args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        check=check,
        text=True,
        capture_output=True,
    )


def is_within_skipped_dir(path: Path) -> bool:
    relative = path.relative_to(REPO_ROOT).as_posix()
    return any(relative == skipped or relative.startswith(f"{skipped}/") for skipped in SKIP_DIRS)


def record(results: list[tuple[bool, str]], ok: bool, message: str) -> None:
    results.append((ok, message))


def check_frontend_build(results: list[tuple[bool, str]], *, require_frontend_build: bool) -> None:
    index_path = REPO_ROOT / "app/frontend/dist/index.html"
    assets_dir = REPO_ROOT / "app/frontend/dist/assets"
    assets = list(assets_dir.glob("*")) if assets_dir.exists() else []
    ok = index_path.is_file() and bool(assets)
    if require_frontend_build:
        record(results, ok, "frontend production build exists at app/frontend/dist")
    else:
        record(results, True, "frontend production build check skipped")


def check_backend_files(results: list[tuple[bool, str]]) -> None:
    missing = [path for path in REQUIRED_BACKEND_FILES if not (REPO_ROOT / path).is_file()]
    record(results, not missing, f"required backend files present ({', '.join(missing) if missing else 'ok'})")


def check_env_documentation(results: list[tuple[bool, str]]) -> None:
    env_example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    app_settings = (REPO_ROOT / "docs/azure/app_settings_reference.md").read_text(encoding="utf-8")
    missing = [name for name in REQUIRED_ENV_VARS if name not in env_example or name not in app_settings]
    record(results, not missing, f"required env vars documented ({', '.join(missing) if missing else 'ok'})")


def check_ignore_rules(results: list[tuple[bool, str]]) -> None:
    paths = [
        "data/synthetic/netsuite/example.csv",
        "data/synthetic/sap_hana/example.csv",
        "data/synthetic/exports/example/manifest.json",
        "app/frontend/dist/index.html",
        "build/erp-simulator.zip",
        ".env",
    ]
    ignored: list[str] = []
    for path in paths:
        result = git("check-ignore", path)
        if result.returncode == 0:
            ignored.append(path)
    missing = sorted(set(paths) - set(ignored))
    record(results, not missing, f"generated/local files are ignored ({', '.join(missing) if missing else 'ok'})")


def check_forbidden_files(results: list[tuple[bool, str]]) -> None:
    findings: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if is_within_skipped_dir(path):
            continue
        if path.is_dir() and path.name in FORBIDDEN_DIR_NAMES:
            findings.append(path.relative_to(REPO_ROOT).as_posix())
        if path.is_file() and (
            path.name in FORBIDDEN_FILE_NAMES
            or path.name.startswith("Dockerfile.")
            or path.name.startswith("docker-compose.")
        ):
            findings.append(path.relative_to(REPO_ROOT).as_posix())
    record(results, not findings, f"no Docker/uv/Kubernetes artifacts remain ({', '.join(findings) if findings else 'ok'})")


def staged_files() -> list[str]:
    result = git("diff", "--cached", "--name-only")
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def is_generated_or_local_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    if normalized == ".env":
        return True
    if normalized.startswith("data/synthetic/") and not normalized.endswith(".gitkeep"):
        return True
    if normalized.startswith("logs/") and not normalized.endswith(".gitkeep"):
        return True
    if normalized.startswith("app/frontend/dist/"):
        return True
    if normalized.startswith("app/frontend/node_modules/"):
        return True
    if normalized.startswith("build/"):
        return True
    return False


def looks_like_placeholder(value: str) -> bool:
    normalized = value.strip().strip("'\"")
    if not normalized or len(normalized) < 12:
        return True
    if normalized.startswith(("os.getenv(", "getenv(", "Field(", "Path(", "settings().")):
        return True
    return any(marker.lower() in normalized.lower() for marker in PLACEHOLDER_MARKERS)


def check_staged_files(results: list[tuple[bool, str]]) -> None:
    files = staged_files()
    generated = [path for path in files if is_generated_or_local_path(path)]
    large = []
    secret_hits = []

    for relative in files:
        path = REPO_ROOT / relative
        if not path.is_file():
            continue
        size = path.stat().st_size
        if size > MAX_STAGED_FILE_BYTES:
            large.append(f"{relative} ({size} bytes)")
        if size > 2_000_000:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in SECRET_ASSIGNMENT.finditer(text):
            key, value = match.groups()
            if not looks_like_placeholder(value):
                secret_hits.append(f"{relative}: {key}")

    record(results, not generated, f"no generated/local files staged ({', '.join(generated) if generated else 'ok'})")
    record(results, not large, f"no staged files over {MAX_STAGED_FILE_BYTES} bytes ({', '.join(large) if large else 'ok'})")
    record(results, not secret_hits, f"no obvious secrets staged ({', '.join(secret_hits) if secret_hits else 'ok'})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-frontend-build",
        action="store_true",
        help="Skip checking app/frontend/dist for source-only CI checks.",
    )
    args = parser.parse_args()

    results: list[tuple[bool, str]] = []
    check_frontend_build(results, require_frontend_build=not args.skip_frontend_build)
    check_backend_files(results)
    check_env_documentation(results)
    check_ignore_rules(results)
    check_forbidden_files(results)
    check_staged_files(results)

    for ok, message in results:
        prefix = "OK" if ok else "FAIL"
        print(f"[{prefix}] {message}")

    failed = [message for ok, message in results if not ok]
    if failed:
        print("\nPreflight failed. Resolve the failed checks before Azure deployment packaging.")
        return 1

    print("\nPreflight passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
