"""Command-line interface. Phase 1 exposes configuration checks only."""

import argparse
import json
from pathlib import Path

from nhanes_sleep import __version__
from nhanes_sleep.config import ConfigError, load_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nhanes-sleep")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate-config", help="Validate protocol v0.2 configuration")
    check.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        parser.error(str(exc))
    print(json.dumps({"status": "valid", "config": config}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
