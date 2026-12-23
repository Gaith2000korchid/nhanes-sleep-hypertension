"""Read-only NHANES dashboard entry point."""

from pathlib import Path

from nhanes_sleep.dashboard import run

run(Path(__file__).resolve().parent / "docs" / "evidence")
