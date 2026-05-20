"""Trigger a Power BI dataset refresh when service principal auth is configured.

The script intentionally behaves as a no-op in local development when Power BI
environment variables are absent. This lets Airflow DAG validation run without a
tenant-specific secret setup.
"""

from __future__ import annotations

import os


def main() -> None:
    workspace_id = os.getenv("POWER_BI_WORKSPACE_ID")
    dataset_id = os.getenv("POWER_BI_DATASET_ID")
    if not workspace_id or not dataset_id:
        print("Power BI workspace/dataset not configured; skipping refresh trigger.")
        return
    print(
        "Power BI refresh placeholder: configure service principal auth and call "
        f"/groups/{workspace_id}/datasets/{dataset_id}/refreshes."
    )


if __name__ == "__main__":
    main()

