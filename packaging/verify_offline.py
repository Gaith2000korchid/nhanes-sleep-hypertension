"""Verify a fresh offline Nextflow run and create sanitized aggregate evidence."""

import argparse
import json
from pathlib import Path

from verify_trace import trace_rows


def task_directory(work, task_hash):
    candidates = [p for p in work.glob(task_hash + "*") if p.is_dir()]
    if len(candidates) != 1:
        raise ValueError("Ambiguous or missing Nextflow task directory")
    return candidates[0]


def verify_offline(work, trace, publication, online):
    rows = trace_rows(trace, "COMPLETED")
    for task_hash, _ in rows.values():
        command = (task_directory(work, task_hash) / ".command.run").read_text()
        for option in ("--network none", "--cap-drop=ALL", "--security-opt=no-new-privileges"):
            if option not in command:
                raise ValueError(f"Missing container control: {option}")
    acquisition = task_directory(work, rows["ACQUIRE"][0])
    stdout = (acquisition / ".command.out").read_text().splitlines()
    records = [json.loads(line) for line in stdout if line.startswith("{")]
    if len(records) != 1 or records[0]["cache"] != 6 or records[0]["download"] != 0:
        raise ValueError("Offline acquisition was not cache-only")
    current = json.loads((publication / "workflow_verification.json").read_text())
    reference = json.loads((online / "workflow_verification.json").read_text())
    for key in ("cohort_sha256", "source_count", "publication_files", "report_inputs"):
        if current[key] != reference[key]:
            raise ValueError(f"Offline verification mismatch: {key}")
    if current["status"] != "pass" or len(current["aggregate_csv_comparisons"]) != 14:
        raise ValueError("Offline numerical verification failed")
    if (publication / "qc/source_manifest.json").read_bytes() != (
        online / "qc/source_manifest.json"
    ).read_bytes():
        raise ValueError("Offline manifest changed")
    return {
        "status": "pass", "completed": sorted(rows), "network_disabled_tasks": len(rows),
        "cached_sources": 6, "downloaded_sources": 0, "manifest_byte_identical": True,
        "cohort_sha256": current["cohort_sha256"], "aggregate_csv_comparisons": 14,
        "publication_files": current["publication_files"],
        "max_abs_numeric_difference": max(
            x["max_abs_numeric_difference"] for x in current["aggregate_csv_comparisons"].values()
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("publication", type=Path)
    parser.add_argument("online", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = verify_offline(args.work, args.trace, args.publication, args.online)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("OFFLINE_WORKFLOW_PASS", len(result["completed"]))
