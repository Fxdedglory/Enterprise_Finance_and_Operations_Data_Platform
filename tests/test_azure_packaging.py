from __future__ import annotations

import zipfile
from pathlib import Path

from scripts.package_app_service_zip import create_package, should_include


def test_app_service_startup_helper_uses_azure_port() -> None:
    startup_script = Path("scripts/start_app_service.py").read_text(encoding="utf-8")

    assert 'os.getenv("PORT", "8000")' in startup_script
    assert "sys.path.append" in startup_script
    assert "--check" in startup_script
    assert "app.backend.main:app" in startup_script
    assert "proxy_headers=True" in startup_script
    assert "antenv" in startup_script
    assert ".python_packages" in startup_script


def test_azure_packaging_docs_keep_no_provisioning_guardrails() -> None:
    checklist = Path("docs/azure/azure_cli_no_provision_checklist.md").read_text(encoding="utf-8")
    package_doc = Path("docs/azure/app_service_deployment_package.md").read_text(encoding="utf-8")

    assert "Do not run create/update/delete commands without explicit user confirmation" in checklist
    assert "az group create" in checklist
    assert "azd up" in checklist
    assert "python scripts/start_app_service.py" in package_doc
    assert "VITE_API_BASE_URL" in package_doc


def test_package_helper_excludes_secrets_and_keeps_forward_slashes(tmp_path: Path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    files = {
        "app/backend/main.py": "print('ok')\n",
        "app/frontend/dist/index.html": "<div></div>\n",
        "app/frontend/dist/assets/index.js": "console.log('ok')\n",
        ".env": "SECRET=value\n",
        ".env.production": "SECRET=value\n",
        "data/example.sqlite": "",
    }
    for relative, content in files.items():
        path = repo_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    output_path = tmp_path / "package.zip"
    count, _ = create_package(
        repo_root,
        output_path,
        tracked_paths=[
            Path("app/backend/main.py"),
            Path(".env"),
            Path(".env.production"),
            Path("data/example.sqlite"),
        ],
        include_frontend_dist=True,
    )

    assert count == 3
    with zipfile.ZipFile(output_path) as archive:
        names = sorted(archive.namelist())

    assert names == [
        "app/backend/main.py",
        "app/frontend/dist/assets/index.js",
        "app/frontend/dist/index.html",
    ]
    assert all("\\" not in name for name in names)


def test_package_helper_allows_env_example_but_rejects_secret_env_files() -> None:
    assert should_include(Path(".env.example"))
    assert not should_include(Path(".env"))
    assert not should_include(Path(".env.production"))
    assert not should_include(Path("keys/private.pem"))
