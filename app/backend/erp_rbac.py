"""Shared ERP role-based access control definitions and helpers."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.backend.erp_workflow import ERP_DATA_ROOT, _json_safe

DEFAULT_ERP_USER = "system.local"
DEFAULT_ERP_ROLE = "System Admin"
RBAC_MATRIX_PATH = ERP_DATA_ROOT / "rbac_matrix.json"

PERMISSIONS = [
    {
        "permission": "module.read",
        "description": "Read ERP module records and workspace pages.",
    },
    {
        "permission": "report.read",
        "description": "Read financial and operational reporting views.",
    },
    {
        "permission": "workflow.preview",
        "description": "Run non-mutating workflow previews.",
    },
    {
        "permission": "workflow.commit",
        "description": "Commit mutating workflow operations for an assigned scope.",
    },
    {
        "permission": "approve",
        "description": "Approve workflow records for an assigned scope.",
    },
    {
        "permission": "post",
        "description": "Post workflow records into operational or accounting state.",
    },
    {
        "permission": "void.reverse",
        "description": "Void, reverse, cancel, or reject workflow records.",
    },
    {
        "permission": "admin.configuration",
        "description": "Commit ERP Administration configuration changes.",
    },
    {
        "permission": "accounting.configuration.run",
        "description": "Run Accounting Configuration diagnostics evidence commits.",
    },
    {
        "permission": "accounting.remediation.generate",
        "description": "Generate Accounting Configuration remediation plans.",
    },
    {
        "permission": "accounting.remediation.apply",
        "description": "Apply, skip, or cancel Accounting Configuration remediation plans.",
    },
    {
        "permission": "financial_close.commit",
        "description": "Commit financial close readiness, soft close, and final close actions.",
    },
    {
        "permission": "cash.workflow.commit",
        "description": "Commit Cash Management bank account and draft cash ledger workflows.",
    },
    {
        "permission": "cash.approve",
        "description": "Approve Cash Management bank reconciliations.",
    },
    {
        "permission": "cash.post",
        "description": "Post Cash Management ledger entries.",
    },
    {
        "permission": "cash.void.reverse",
        "description": "Void Cash Management ledger entries.",
    },
    {
        "permission": "budget.workflow.commit",
        "description": "Commit Budget Management draft version and line workflows.",
    },
    {
        "permission": "budget.approve",
        "description": "Approve Budget Management versions.",
    },
    {
        "permission": "budget.post",
        "description": "Activate or lock Budget Management versions.",
    },
    {
        "permission": "budget.void.reverse",
        "description": "Reject, archive, or void Budget Management records.",
    },
    {
        "permission": "forecast.workflow.commit",
        "description": "Commit Forecast Management draft version, line, and assumption workflows.",
    },
    {
        "permission": "forecast.approve",
        "description": "Approve Forecast Management versions.",
    },
    {
        "permission": "forecast.post",
        "description": "Activate or lock Forecast Management versions.",
    },
    {
        "permission": "forecast.void.reverse",
        "description": "Reject, archive, or void Forecast Management records.",
    },
    {
        "permission": "audit_log.read",
        "description": "Read the ERP workflow operation audit log.",
    },
]

ROLES: list[dict[str, Any]] = [
    {
        "role": "System Admin",
        "description": "Full ERP platform administration and workflow access.",
        "permissions": ["*"],
    },
    {
        "role": "ERP Admin",
        "description": "Administration configuration owner with audit visibility.",
        "permissions": [
            "admin.configuration",
            "accounting.configuration.run",
            "accounting.remediation.apply",
            "accounting.remediation.generate",
            "audit_log.read",
            "budget.approve",
            "budget.post",
            "budget.void.reverse",
            "budget.workflow.commit",
            "cash.approve",
            "cash.post",
            "cash.void.reverse",
            "cash.workflow.commit",
            "forecast.approve",
            "forecast.post",
            "forecast.void.reverse",
            "forecast.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "Controller",
        "description": "General Ledger approval, posting, financial close, and reporting owner.",
        "permissions": [
            "audit_log.read",
            "accounting.configuration.run",
            "accounting.remediation.generate",
            "budget.approve",
            "budget.post",
            "budget.void.reverse",
            "budget.workflow.commit",
            "cash.approve",
            "cash.post",
            "cash.void.reverse",
            "cash.workflow.commit",
            "financial_close.commit",
            "forecast.approve",
            "forecast.post",
            "forecast.void.reverse",
            "forecast.workflow.commit",
            "gl.approve",
            "gl.post",
            "gl.void.reverse",
            "gl.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "Accountant",
        "description": "General Ledger journal operator without administration authority.",
        "permissions": [
            "budget.workflow.commit",
            "cash.workflow.commit",
            "forecast.workflow.commit",
            "gl.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "AP Specialist",
        "description": "Accounts Payable vendor, invoice, payment run, and AP reporting operator.",
        "permissions": [
            "ap.approve",
            "ap.post",
            "ap.void.reverse",
            "ap.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "AR Specialist",
        "description": "Accounts Receivable customer, invoice, cash receipt, and AR reporting operator.",
        "permissions": [
            "ar.approve",
            "ar.post",
            "ar.void.reverse",
            "ar.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "Procurement Manager",
        "description": "Procurement requisition, purchase order, and receiving workflow operator.",
        "permissions": [
            "module.read",
            "procurement.approve",
            "procurement.post",
            "procurement.void.reverse",
            "procurement.workflow.commit",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "Inventory Manager",
        "description": "Inventory item, warehouse, transaction, and cycle count workflow operator.",
        "permissions": [
            "inventory.approve",
            "inventory.post",
            "inventory.void.reverse",
            "inventory.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "Fixed Asset Manager",
        "description": "Fixed Asset register, depreciation, transfer, and disposal workflow operator.",
        "permissions": [
            "fixed_assets.approve",
            "fixed_assets.post",
            "fixed_assets.void.reverse",
            "fixed_assets.workflow.commit",
            "module.read",
            "report.read",
            "workflow.preview",
        ],
    },
    {
        "role": "Auditor",
        "description": "Read-only ERP reporting and audit-log reviewer.",
        "permissions": [
            "audit_log.read",
            "module.read",
            "report.read",
        ],
    },
]

DOMAIN_ALIASES = {
    "ap": "ap",
    "ar": "ar",
    "budget": "budget",
    "cash": "cash",
    "fa": "fixed_assets",
    "forecast": "forecast",
    "financial-close": "financial_close",
    "gl": "gl",
    "inventory": "inventory",
    "procurement": "procurement",
}

ACTION_PERMISSIONS = {
    "approve": "approve",
    "activate": "post",
    "archive": "void.reverse",
    "cancel": "void.reverse",
    "capitalize": "post",
    "final-close": "financial_close.commit",
    "issue": "workflow.commit",
    "lock": "post",
    "post": "post",
    "post-adjustments": "post",
    "reject": "void.reverse",
    "reopen": "void.reverse",
    "return-draft": "workflow.commit",
    "soft-close": "financial_close.commit",
    "start": "workflow.commit",
    "status": "workflow.commit",
    "submit": "workflow.commit",
    "void": "void.reverse",
}


@dataclass(frozen=True)
class ERPUserContext:
    user: str
    role: str


class ERPAuthorizationService:
    """Authorize ERP requests using the local role matrix.

    Local development and existing tests intentionally default missing user and role headers to
    System Admin, preserving current behavior until callers opt into role-specific checks.
    """

    def __init__(self, matrix_path: Path = RBAC_MATRIX_PATH) -> None:
        self.matrix_path = matrix_path
        self._roles = {role["role"]: set(role["permissions"]) for role in ROLES}

    def context_from_headers(self, user_header: str | None, role_header: str | None) -> ERPUserContext:
        role = (role_header or DEFAULT_ERP_ROLE).strip() or DEFAULT_ERP_ROLE
        user = (user_header or DEFAULT_ERP_USER).strip() or DEFAULT_ERP_USER
        return ERPUserContext(user=user, role=role)

    def permission_for_request(self, method: str, path: str) -> str | None:
        normalized_path = path.rstrip("/").lower()
        if normalized_path == "/api/erp/admin/audit-log" and method.upper() == "GET":
            return "audit_log.read"
        if normalized_path.startswith("/api/erp/analytics/") and method.upper() == "GET":
            return "report.read"
        if method.upper() != "POST" or not normalized_path.endswith("/commit"):
            return None

        parts = [part for part in normalized_path.strip("/").split("/") if part]
        if len(parts) < 4 or parts[0:2] != ["api", "erp"]:
            return None

        area = parts[2]
        if area == "admin":
            if (
                normalized_path.startswith("/api/erp/admin/accounting-configuration/diagnostics/")
                and normalized_path.endswith("/commit")
            ):
                return "accounting.configuration.run"
            if normalized_path == "/api/erp/admin/accounting-configuration/remediation-runs/commit":
                return "accounting.remediation.generate"
            if (
                normalized_path.startswith("/api/erp/admin/accounting-configuration/remediation-runs/")
                or normalized_path.startswith("/api/erp/admin/accounting-configuration/remediation-actions/")
            ) and normalized_path.endswith("/commit"):
                return "accounting.remediation.apply"
            return "admin.configuration"
        if area == "financial-close":
            return "financial_close.commit"

        domain = DOMAIN_ALIASES.get(area)
        if not domain:
            return None

        action = self._action_from_commit_path(parts)
        base_permission = ACTION_PERMISSIONS.get(action, "workflow.commit")
        return base_permission if domain == "financial_close" else f"{domain}.{base_permission}"

    def authorize(
        self,
        context: ERPUserContext,
        permission: str,
        *,
        path: str | None = None,
    ) -> dict[str, Any]:
        if self.is_allowed(context.role, permission):
            return self.authorization_metadata(context, permission, "allowed")
        raise HTTPException(
            status_code=403,
            detail={
                "status": "forbidden",
                "authorization_result": "denied",
                "role": context.role,
                "user": context.user,
                "permission": permission,
                "path": path or "",
                "message": f"ERP role {context.role} is not authorized for {permission}.",
            },
        )

    def authorization_metadata(
        self,
        context: ERPUserContext,
        permission: str,
        authorization_result: str,
    ) -> dict[str, Any]:
        return {
            "user": context.user,
            "role": context.role,
            "permission_checked": permission,
            "authorization_result": authorization_result,
        }

    def is_allowed(self, role: str, permission: str) -> bool:
        permissions = self._roles.get(role)
        if permissions is None:
            return False
        if "*" in permissions or permission in permissions:
            return True
        if permission.endswith(".workflow.commit") and "workflow.commit" in permissions:
            return True
        if permission.endswith(".approve") and "approve" in permissions:
            return True
        if permission.endswith(".post") and "post" in permissions:
            return True
        if permission.endswith(".void.reverse") and "void.reverse" in permissions:
            return True
        return False

    def matrix_payload(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "default_user": DEFAULT_ERP_USER,
            "default_role": DEFAULT_ERP_ROLE,
            "headers": {
                "user": "X-ERP-User",
                "role": "X-ERP-Role",
            },
            "permissions": PERMISSIONS,
            "roles": ROLES,
            "matrix": self.role_permission_rows(),
        }

    def role_permission_rows(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        role_lookup = {role["role"]: role for role in ROLES}
        for role_name in role_lookup:
            role_permissions = self._roles[role_name]
            for permission in PERMISSIONS:
                permission_key = permission["permission"]
                rows.append(
                    {
                        "role": role_name,
                        "permission": permission_key,
                        "allowed": "*" in role_permissions or permission_key in role_permissions,
                    }
                )
        return rows

    def ensure_matrix_file(self) -> None:
        if self.matrix_path.exists():
            return
        self.matrix_path.parent.mkdir(parents=True, exist_ok=True)
        self.matrix_path.write_text(
            json.dumps(_json_safe(self.matrix_payload()), indent=2) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _action_from_commit_path(parts: list[str]) -> str:
        if len(parts) < 5:
            return "workflow"
        action_candidate = parts[-2]
        if action_candidate in ACTION_PERMISSIONS:
            return action_candidate
        return "workflow"
