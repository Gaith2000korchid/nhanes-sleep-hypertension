"""Validate actual completed and cached Nextflow process statuses."""

import csv
import json
import sys
from pathlib import Path

EXPECTED = {"ACQUIRE", "QUALITY", "COHORT", "DESCRIBE", "REGRESS", "AUDIT", "SENSITIVITY", "REPORT"}


def trace(path, status):
    with path.open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    names = {row["name"].split(" (")[0] for row in rows}
    if names != EXPECTED or len(rows) != len(EXPECTED):
        raise ValueError("Unexpected task names or count")
    if any(row["status"] != status for row in rows):
        raise ValueError(f"Expected all {status}")
    return sorted(names)


if __name__ == "__main__":
    first, resumed, out = map(Path, sys.argv[1:])
    result = {"completed": trace(first, "COMPLETED"), "cached": trace(resumed, "CACHED")}
    out.write_text(json.dumps(result, indent=2)+"\n")
    print("NEXTFLOW_RESUME_PASS", len(result["cached"]))
