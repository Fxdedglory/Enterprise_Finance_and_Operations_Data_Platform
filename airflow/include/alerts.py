"""Airflow alert helpers for enterprise platform DAGs."""

from __future__ import annotations

import os
from typing import Any

import requests
from airflow.utils.email import send_email


def _context_summary(context: dict[str, Any]) -> str:
    dag_id = context.get("dag").dag_id if context.get("dag") else "unknown_dag"
    task_id = context.get("task_instance").task_id if context.get("task_instance") else "unknown_task"
    run_id = context.get("run_id", "unknown_run")
    exception = context.get("exception")
    return f"DAG={dag_id} TASK={task_id} RUN={run_id} ERROR={exception}"


def notify_slack(context: dict[str, Any]) -> None:
    webhook = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook:
        return
    requests.post(
        webhook,
        json={"text": f"Enterprise data platform alert: {_context_summary(context)}"},
        timeout=10,
    )


def notify_email(context: dict[str, Any]) -> None:
    recipients = os.getenv("ALERT_EMAIL_TO")
    if not recipients:
        return
    send_email(
        to=[item.strip() for item in recipients.split(",") if item.strip()],
        subject="Enterprise Data Platform DAG Failure",
        html_content=f"<pre>{_context_summary(context)}</pre>",
    )


def notify_failure(context: dict[str, Any]) -> None:
    notify_slack(context)
    notify_email(context)

