"""Validate actual completed and cached Nextflow process statuses and task identities."""

import csv
import json
import sys
from pathlib import Path

EXPECTED = {"ACQUIRE", "QUALITY", "COHORT", "DESCRIBE", "REGRESS", "AUDIT", "SENSITIVITY", "REPORT"}


def trace_rows(path, status):
    with path.open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    names = {row["name"].split(" (")[0] for row in rows}
    if names != EXPECTED or len(rows) != len(EXPECTED):
        raise ValueError("Unexpected task names or count")
    if any(row["status"] != status for row in rows):
        raise ValueError(f"Expected all {status}")
    if status == "COMPLETED" and any(row["exit"] != "0" for row in rows):
        raise ValueError("Completed task has nonzero exit status")
    if any(not row["hash"] or not row["container"] for row in rows):
        raise ValueError("Missing task hash or container")
    return {row["name"].split(" (")[0]: (row["hash"], row["container"]) for row in rows}


def trace(path, status):
    return sorted(trace_rows(path, status))


def verify_resume(first, resumed):
    completed = trace_rows(first, "COMPLETED")
    cached = trace_rows(resumed, "CACHED")
    if completed != cached:
        raise ValueError("Cached task identity differs from completed task")
    return {"completed": sorted(completed), "cached": sorted(cached)}


if __name__ == "__main__":
    first, resumed, out = map(Path, sys.argv[1:])
    result = verify_resume(first, resumed)
    out.write_text(json.dumps(result, indent=2)+"\n")
    print("NEXTFLOW_RESUME_PASS", len(result["cached"]))
