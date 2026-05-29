from __future__ import annotations

from pathlib import Path


def test_app_service_startup_helper_uses_azure_port() -> None:
    startup_script = Path("scripts/start_app_service.py").read_text(encoding="utf-8")

    assert 'os.getenv("PORT", "8000")' in startup_script
    assert "sys.path.append" in startup_script
    assert "--check" in startup_script
    assert "app.backend.main:app" in startup_script
    assert "proxy_headers=True" in startup_script


def test_azure_packaging_docs_keep_no_provisioning_guardrails() -> None:
    checklist = Path("docs/azure/azure_cli_no_provision_checklist.md").read_text(encoding="utf-8")
    package_doc = Path("docs/azure/app_service_deployment_package.md").read_text(encoding="utf-8")

    assert "Do not run create/update/delete commands without explicit user confirmation" in checklist
    assert "az group create" in checklist
    assert "azd up" in checklist
    assert "python scripts/start_app_service.py" in package_doc
    assert "VITE_API_BASE_URL" in package_doc
