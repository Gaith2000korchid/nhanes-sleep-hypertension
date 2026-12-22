"""Command-line interface for configuration and NHANES ingestion."""

import argparse
import json
from pathlib import Path

from nhanes_sleep import __version__
from nhanes_sleep.config import ConfigError, load_config
from nhanes_sleep.ingestion import IngestionError, ingest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nhanes-sleep")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate-config", help="Validate protocol v0.2 configuration")
    check.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    acquire = sub.add_parser("ingest", help="Download and verify the six CDC XPT files")
    acquire.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    acquire.add_argument("--raw-dir", type=Path, default=Path("data/raw/2017-2018"))
    acquire.add_argument(
        "--manifest", type=Path, default=Path("results/qc/source_manifest.json")
    )
    acquire.add_argument("--reference-manifest", type=Path)
    mode = acquire.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true")
    mode.add_argument("--refresh", action="store_true")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        if args.command == "validate-config":
            result = {"status": "valid", "config": config}
        else:
            result = ingest(
                args.raw_dir,
                args.manifest,
                offline=args.offline,
                refresh=args.refresh,
                reference_manifest=args.reference_manifest,
            )
    except (ConfigError, IngestionError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
