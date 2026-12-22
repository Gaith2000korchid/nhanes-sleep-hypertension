"""Command-line interface for configuration, ingestion and data quality."""

import argparse
import json
import subprocess
from pathlib import Path

from nhanes_sleep import __version__
from nhanes_sleep.cohort import CohortError, run_cohort
from nhanes_sleep.config import ConfigError, load_config
from nhanes_sleep.descriptive import DescriptiveError, run_descriptive
from nhanes_sleep.ingestion import IngestionError, ingest
from nhanes_sleep.quality import QualityError, run_quality
from nhanes_sleep.regression import RegressionError, run_regression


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
    qc = sub.add_parser("quality", help="Verify and merge raw sources without clinical recoding")
    qc.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    qc.add_argument("--raw-dir", type=Path, default=Path("data/raw/2017-2018"))
    qc.add_argument(
        "--reference-manifest", type=Path,
        default=Path("docs/evidence/nhanes_2017_2018_manifest.json"),
    )
    qc.add_argument("--output", type=Path, default=Path("data/processed/merged_raw.csv"))
    qc.add_argument("--report", type=Path, default=Path("results/qc/data_quality.json"))
    qc.add_argument("--markdown", type=Path, default=Path("results/qc/data_quality.md"))
    cohort = sub.add_parser("cohort", help="Derive clinical variables and survey domains")
    cohort.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    cohort.add_argument("--input", type=Path, default=Path("data/processed/merged_raw.csv"))
    cohort.add_argument(
        "--quality-reference", type=Path, default=Path("docs/evidence/phase3_data_quality.json"),
    )
    cohort.add_argument("--output", type=Path, default=Path("data/processed/cohort.csv"))
    cohort.add_argument("--report", type=Path, default=Path("results/qc/cohort.json"))
    cohort.add_argument("--markdown", type=Path, default=Path("results/qc/cohort.md"))
    desc = sub.add_parser("describe", help="Run R survey weighted descriptive analysis")
    desc.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    desc.add_argument("--input", type=Path, default=Path("data/processed/cohort.csv"))
    desc.add_argument(
        "--reference", type=Path, default=Path("docs/evidence/phase4_cohort.json")
    )
    desc.add_argument("--out", type=Path, default=Path("results/descriptive"))
    desc.add_argument("--script", type=Path, default=Path("analysis/survey_descriptive.R"))
    reg = sub.add_parser("regress", help="Run protocol survey-weighted logistic models")
    reg.add_argument("--config", type=Path, default=Path("configs/analysis.yaml"))
    reg.add_argument("--input", type=Path, default=Path("data/processed/cohort.csv"))
    reg.add_argument("--reference", type=Path, default=Path("docs/evidence/phase4_cohort.json"))
    reg.add_argument("--out", type=Path, default=Path("results/regression"))
    reg.add_argument("--script", type=Path, default=Path("analysis/survey_regression.R"))
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        if args.command == "validate-config":
            result = {"status": "valid", "config": config}
        elif args.command == "ingest":
            result = ingest(
                args.raw_dir,
                args.manifest,
                offline=args.offline,
                refresh=args.refresh,
                reference_manifest=args.reference_manifest,
            )
        elif args.command == "quality":
            result = run_quality(
                args.raw_dir, args.reference_manifest, args.output, args.report, args.markdown,
            )
        elif args.command == "cohort":
            result = run_cohort(
                args.input, args.quality_reference, args.output, args.report, args.markdown,
            )
        elif args.command == "describe":
            result = run_descriptive(args.input, args.reference, args.out, args.script)
        else:
            result = run_regression(args.input, args.reference, args.out, args.script)
    except (
        ConfigError, IngestionError, QualityError, CohortError, DescriptiveError,
        RegressionError, OSError, subprocess.CalledProcessError,
    ) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
