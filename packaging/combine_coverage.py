"""Combine coverage.py JSON execution sets from tests and real-data integration."""

import json
import sys
from pathlib import Path


def combine(unit, real):
    if not unit["meta"]["branch_coverage"] or not real["meta"]["branch_coverage"]:
        raise ValueError("Branch coverage required")
    if unit["files"].keys() != real["files"].keys():
        raise ValueError("Coverage file sets differ")
    totals = {"num_statements": 0, "covered_lines": 0,
              "num_branches": 0, "covered_branches": 0}
    modules = {}
    for name in sorted(unit["files"]):
        a, b = unit["files"][name], real["files"][name]
        al, bl = set(a["executed_lines"]), set(b["executed_lines"])
        aa = {tuple(x) for x in a["executed_branches"]}
        ba = {tuple(x) for x in b["executed_branches"]}
        all_lines = al | set(a["missing_lines"])
        all_branches = aa | {tuple(x) for x in a["missing_branches"]}
        if all_lines != bl | set(b["missing_lines"]) or all_branches != (
            ba | {tuple(x) for x in b["missing_branches"]}
        ):
            raise ValueError(f"Coverage universe changed: {name}")
        values = {"num_statements": len(all_lines), "covered_lines": len(al | bl),
                  "num_branches": len(all_branches), "covered_branches": len(aa | ba)}
        for key, value in values.items():
            totals[key] += value
        denominator = values["num_statements"] + values["num_branches"]
        modules[name] = {**values, "percent_covered": (
            100 * (values["covered_lines"] + values["covered_branches"]) / denominator
            if denominator else 100.0
        )}
    percent = 100 * (totals["covered_lines"] + totals["covered_branches"]) / (
        totals["num_statements"] + totals["num_branches"]
    )
    if percent < 80:
        raise ValueError(f"Combined coverage below 80%: {percent:.3f}")
    return {"status": "pass", "unit_totals": unit["totals"], "real_totals": real["totals"],
            "combined": {**totals, "percent_covered": percent}, "modules": modules}


if __name__ == "__main__":
    unit, real, output = map(Path, sys.argv[1:])
    report = combine(json.loads(unit.read_text()), json.loads(real.read_text()))
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("COMBINED_COVERAGE", report["combined"]["percent_covered"])
