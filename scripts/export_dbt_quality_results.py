"""Export dbt test run results into platform observability logs."""

from __future__ import annotations

import argparse
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dbt-target-dir", type=Path, default=Path("dbt/target"))
    args = parser.parse_args()
    run_results_path = args.dbt_target_dir / "run_results.json"
    if not run_results_path.exists():
        print(f"No dbt run_results.json found at {run_results_path}; skipping export.")
        return

    run_results = json.loads(run_results_path.read_text(encoding="utf-8"))
    invocation_id = run_results.get("metadata", {}).get("invocation_id")
    output_path = Path("logs/data_quality_results.jsonl")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    executed_at = datetime.now(UTC).replace(tzinfo=None).isoformat()
    with output_path.open("a", encoding="utf-8") as handle:
        for result in run_results.get("results", []):
            unique_id = result.get("unique_id", "")
            if not unique_id.startswith("test."):
                continue
            payload = {
                "result_id": str(uuid.uuid4()),
                "invocation_id": invocation_id,
                "model_name": unique_id.split(".")[-2] if "." in unique_id else unique_id,
                "test_name": unique_id,
                "test_status": result.get("status"),
                "failure_count": result.get("failures"),
                "executed_at": executed_at,
                "metadata": {"execution_time": result.get("execution_time")},
            }
            handle.write(json.dumps(payload) + "\n")
    print(f"Exported dbt quality results to {output_path}")


if __name__ == "__main__":
    main()

