from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_continuous_runner_rejects_fast_interval(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_continuous_generation.py",
            "--output-root",
            str(tmp_path / "synthetic"),
            "--interval-seconds",
            "1",
            "--min-interval-seconds",
            "5",
            "--cycles",
            "1",
        ],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "must be at least 5 seconds" in result.stderr


def test_continuous_runner_requires_explicit_infinite_opt_in(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_continuous_generation.py",
            "--output-root",
            str(tmp_path / "synthetic"),
            "--interval-seconds",
            "5",
            "--cycles",
            "0",
        ],
        cwd=Path(__file__).resolve().parents[1],
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode != 0
    assert "--cycles 0 is disabled by default" in result.stderr
