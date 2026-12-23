"""Check that the dependency advisory scan completed; summarize, never hide findings."""

import json
import sys
from pathlib import Path


def summarize(path, exit_code):
    report = json.loads(path.read_text())
    dependencies = report["dependencies"]
    if not dependencies or report.get("fixes"):
        raise ValueError("Unexpected dependency audit result")
    skipped = [d for d in dependencies if "skip_reason" in d]
    findings = [
        {"package": d["name"], "version": d["version"], "id": v["id"],
         "fix_versions": v.get("fix_versions", [])}
        for d in dependencies if "skip_reason" not in d for v in d["vulns"]
    ]
    if skipped or exit_code != int(bool(findings)):
        raise ValueError("Incomplete or inconsistent dependency advisory scan")
    return {"status": "findings" if findings else "pass",
            "packages_checked": len(dependencies), "skipped": len(skipped),
            "advisory_count": len(findings), "findings": findings,
            "scope": "locked Python runtime and dashboard, Linux Python 3.12",
            "scanner": "pip-audit 2.9.0; PyPI advisory service"}


if __name__ == "__main__":
    result = summarize(Path(sys.argv[1]), int(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("DEPENDENCY_AUDIT", result["status"], result["advisory_count"])
