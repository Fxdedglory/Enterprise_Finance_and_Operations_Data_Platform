"""Run the ERP simulator as a safe local continuous source-system loop."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from scripts.generation_service import (  # noqa: E402
    request_continuous_stop,
    run_incremental_cycle,
    run_seed_cycle,
    stop_file_path,
    write_generation_status,
)


def _bool_env(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=Path(os.getenv("SIMULATOR_DATA_ROOT", "data/synthetic")))
    parser.add_argument("--export-root", type=Path, default=None)
    parser.add_argument(
        "--interval-seconds",
        type=int,
        default=int(os.getenv("SIMULATOR_CONTINUOUS_INTERVAL_SECONDS", "60")),
    )
    parser.add_argument("--seed", type=int, default=int(os.getenv("SIMULATOR_DEFAULT_SEED", "42")))
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--business-date", default=None)
    parser.add_argument(
        "--cycles",
        type=int,
        default=int(os.getenv("SIMULATOR_CONTINUOUS_CYCLES", "1")),
        help="Number of incremental cycles to run. Use 0 only with --allow-infinite.",
    )
    parser.add_argument(
        "--max-cycles",
        type=int,
        default=int(os.getenv("SIMULATOR_MAX_CONTINUOUS_CYCLES", "96")),
    )
    parser.add_argument(
        "--min-interval-seconds",
        type=int,
        default=int(os.getenv("SIMULATOR_MIN_CONTINUOUS_INTERVAL_SECONDS", "5")),
    )
    parser.add_argument(
        "--allow-infinite",
        action="store_true",
        default=_bool_env(os.getenv("SIMULATOR_ALLOW_INFINITE_CONTINUOUS", "false")),
        help="Allow --cycles 0 for an operator-owned local process.",
    )
    parser.add_argument("--seed-on-start", action="store_true")
    parser.add_argument("--request-stop", action="store_true")
    args = parser.parse_args()

    export_root = args.export_root or Path(
        os.getenv("SIMULATOR_EXPORT_ROOT", str(args.output_root / "exports"))
    )

    if args.request_stop:
        status = request_continuous_stop(args.output_root)
        print(status["message"])
        return

    if args.interval_seconds < args.min_interval_seconds:
        parser.error(
            "--interval-seconds must be at least "
            f"{args.min_interval_seconds} seconds for a safe local loop."
        )
    if args.cycles < 0:
        parser.error("--cycles must be zero or greater.")
    if args.cycles == 0 and not args.allow_infinite:
        parser.error("--cycles 0 is disabled by default. Add --allow-infinite for a supervised local run.")
    if args.cycles > args.max_cycles and not args.allow_infinite:
        parser.error(f"--cycles cannot exceed {args.max_cycles} unless --allow-infinite is set.")
    if args.scale < 1 or args.scale > 20:
        parser.error("--scale must be between 1 and 20.")

    stop_path = stop_file_path(args.output_root)
    if stop_path.exists():
        stop_path.unlink()

    write_generation_status(
        args.output_root,
        {
            "status": "running",
            "is_running": True,
            "mode": "continuous",
            "message": (
                "Continuous generation runner started with "
                f"cycles={args.cycles}, interval_seconds={args.interval_seconds}."
            ),
            "guardrails": {
                "min_interval_seconds": args.min_interval_seconds,
                "max_cycles": args.max_cycles,
                "allow_infinite": args.allow_infinite,
            },
        },
    )

    if args.seed_on_start:
        run = run_seed_cycle(
            args.output_root,
            seed=args.seed,
            scale=args.scale,
            export_root=export_root,
            validate=True,
        )
        print(f"{run['generation_run_id']} {run['status']} seed rows={run['row_count']}")

    completed_cycles = 0
    try:
        while args.cycles == 0 or completed_cycles < args.cycles:
            if stop_path.exists():
                break
            run = run_incremental_cycle(
                args.output_root,
                business_date=args.business_date,
                seed=args.seed + completed_cycles,
                export_root=export_root,
                validate=True,
                mode="continuous",
            )
            completed_cycles += 1
            print(
                f"{run['generation_run_id']} {run['status']} incremental "
                f"rows={run['row_count']} validation={run['validation_status']}"
            )
            if args.cycles and completed_cycles >= args.cycles:
                break
            write_generation_status(
                args.output_root,
                {
                    "status": "sleeping",
                    "is_running": True,
                    "mode": "continuous",
                    "message": f"Continuous runner sleeping for {args.interval_seconds} seconds.",
                },
            )
            time.sleep(args.interval_seconds)
    finally:
        status = "stopped" if stop_path.exists() else "idle"
        message = (
            "Continuous generation runner stopped by request."
            if stop_path.exists()
            else "Continuous generation runner finished."
        )
        write_generation_status(
            args.output_root,
            {
                "status": status,
                "is_running": False,
                "mode": "continuous",
                "current_run_id": "",
                "message": message,
            },
        )
        if stop_path.exists():
            stop_path.unlink()
        print(message)


if __name__ == "__main__":
    main()
