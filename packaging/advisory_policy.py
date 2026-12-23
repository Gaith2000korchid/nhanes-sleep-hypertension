"""Gate new Python advisories; the existing unpatched dashboard risk is explicit."""

import json
import sys
from pathlib import Path


def validate(runtime, dashboard):
    if runtime["status"] != "pass" or runtime["advisory_count"] != 0:
        raise ValueError("Scientific runtime dependency advisory requires review")
    allowed = {("pillow", "13.0.0", "GHSA-rr9w-vmjp-9cg9")}
    for item in dashboard["findings"]:
        identity = (item["package"], item["version"], item["id"])
        if identity not in allowed or item["fix_versions"]:
            raise ValueError("New advisory or available fix requires review")
    return {"status": "review_required" if dashboard["findings"] else "pass",
            "runtime_advisories": runtime["advisory_count"],
            "dashboard_advisories": dashboard["advisory_count"],
            "unpatched_dashboard_only": bool(dashboard["findings"]),
            "policy": "Local aggregate dashboard only; no external deployment; "
                      "new findings or published fixes fail the gate."}


if __name__ == "__main__":
    runtime, dashboard, output = map(Path, sys.argv[1:])
    report = validate(json.loads(runtime.read_text()), json.loads(dashboard.read_text()))
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("ADVISORY_POLICY", report["status"])
