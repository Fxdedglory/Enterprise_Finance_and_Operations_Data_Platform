from __future__ import annotations

import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "docs" / "erp" / "erp-site-integration-manifest.json"


def test_erp_site_integration_manifest_exists_and_has_required_fields() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    required_fields = {
        "app_name",
        "app_slug",
        "recommended_url",
        "local_frontend_url",
        "local_backend_url",
        "health_endpoint",
        "frontend_routes",
        "backend_api_namespaces",
        "required_env_vars",
        "required_secrets",
        "production_dependencies",
        "deployment_status",
        "known_blockers",
        "screenshots_location",
        "release_baseline_commit",
        "repo_path",
        "site_wide_integration_status",
        "recommended_launcher_status",
        "launch_action_state",
    }

    assert required_fields <= set(manifest)
    assert manifest["app_slug"] == "erp"
    assert manifest["recommended_url"] == "https://erp.teemails.com"
    assert manifest["launch_action_state"] == "disabled_until_hosting_dns_approved"
    assert manifest["site_wide_integration_status"] == "manifest_ready"
    assert manifest["recommended_launcher_status"] == "Manifest ready"
    assert any(route["path"] == "/erp-dashboard" for route in manifest["frontend_routes"])
    assert any(namespace["namespace"] == "/api/erp/gl/*" for namespace in manifest["backend_api_namespaces"])
