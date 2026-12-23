"""Summarize native coverage.py combined data and verify coverage invariants."""

import json
import sys
from pathlib import Path


def summarize(unit, real, combined):
    reports = (unit, real, combined)
    if not all(r["meta"]["branch_coverage"] for r in reports):
        raise ValueError("Branch coverage required")
    if not all(r["files"].keys() == unit["files"].keys() for r in reports):
        raise ValueError("Coverage file sets differ")
    modules = {}
    for name in sorted(combined["files"]):
        a, b, c = [r["files"][name]["summary"] for r in reports]
        for key in ("num_statements", "num_branches"):
            if not a[key] == b[key] == c[key]:
                raise ValueError(f"Coverage denominator changed: {name}/{key}")
        for key in ("covered_lines", "covered_branches"):
            if c[key] < max(a[key], b[key]):
                raise ValueError(f"Combined coverage lost execution: {name}/{key}")
        modules[name] = {key: c[key] for key in (
            "num_statements", "num_branches", "covered_lines",
            "covered_branches", "percent_covered",
        )}
    totals = combined["totals"]
    if totals["percent_covered"] < 80:
        raise ValueError("Combined coverage below 80%")
    return {"status": "pass", "method": "coverage.py native data combination",
            "unit_totals": unit["totals"], "real_totals": real["totals"],
            "combined": totals, "modules": modules}


if __name__ == "__main__":
    unit, real, combined, output = map(Path, sys.argv[1:])
    report = summarize(*(json.loads(p.read_text()) for p in (unit, real, combined)))
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("COMBINED_COVERAGE", report["combined"]["percent_covered"])
