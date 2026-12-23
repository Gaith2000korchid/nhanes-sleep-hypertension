"""Audit actual image package inventory against Ubuntu and CRAN advisory sources."""

import argparse
import collections
import json
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen


def r_inventory(image):
    code = (
        'p <- installed.packages(); '
        'write.table(p[,c("Package","Version","Priority","LibPath")],'
        'row.names=FALSE, sep="\\t", quote=FALSE)'
    )
    import csv

    raw = subprocess.check_output(
        ["docker", "run", "--rm", "--network", "none", image, "Rscript", "-e", code],
        text=True,
    )
    return list(csv.DictReader(raw.splitlines(), delimiter="\t"))


def scan_r(image, lock):
    inventory = r_inventory(image)
    expected = {(p["package"], p["version"]) for p in lock["packages"]}
    installed = {(p["Package"], p["Version"]) for p in inventory}
    if not expected <= installed:
        raise ValueError("R lock inventory mismatch")
    packages = sorted({(p["Package"], p["Version"]) for p in inventory
                       if p["Priority"] != "base"})
    queries = [{"package": {"name": name, "ecosystem": "CRAN"}, "version": version}
               for name, version in packages]
    request = Request("https://api.osv.dev/v1/querybatch",
                      data=json.dumps({"queries": queries}).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=90) as response:
        results = json.load(response)["results"]
    if len(results) != len(packages):
        raise ValueError("Incomplete CRAN advisory response")
    findings = [{"package": name, "version": version, "id": item["id"]}
                for (name, version), result in zip(packages, results, strict=True)
                for item in result.get("vulns", [])]
    return {"status": "findings" if findings else "pass", "source": "OSV CRAN querybatch",
            "locked_packages": len(expected), "installed_package_entries": len(inventory),
            "queried_nonbase_versions": len(packages), "findings": findings,
            "inventory": inventory, "r_core": lock["r_version"],
            "limitations": "CRAN advisory coverage only; base R core and source binaries "
                           "are not certified by this query."}


def scan_os(report):
    results = [r for r in report.get("Results", []) if r.get("Class") == "os-pkgs"]
    if not results or not any(r.get("Packages") for r in results):
        raise ValueError("OS package inventory missing from scanner output")
    findings = [{"package": v["PkgName"], "installed": v["InstalledVersion"],
                 "fixed": v.get("FixedVersion", ""), "id": v["VulnerabilityID"],
                 "severity": v["Severity"]}
                for r in results for v in r.get("Vulnerabilities", [])]
    return {"status": "findings" if findings else "pass",
            "source": "Trivy Ubuntu OS package advisories",
            "os": report.get("Metadata", {}).get("OS"),
            "packages_scanned": sum(len(r.get("Packages", [])) for r in results),
            "severity_counts": dict(collections.Counter(v["severity"] for v in findings)),
            "fix_available_count": sum(bool(v["fixed"]) for v in findings),
            "findings": findings,
            "limitations": "OS-managed packages only; source-built R, Python and other "
                           "binaries are not comprehensively covered."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("trivy_report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    lock = json.loads(Path("packaging/r-lock.json").read_text())
    for name, data in (
        ("linux", scan_os(json.loads(args.trivy_report.read_text()))),
        ("cran", scan_r(args.image, lock)),
    ):
        (args.output / (name + ".json")).write_text(json.dumps(data, indent=2, sort_keys=True)
                                                   + "\n")
        print("PLATFORM_AUDIT", name, data["status"], len(data["findings"]))
