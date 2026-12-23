"""Fail-closed checks for a containerized execution against frozen aggregate evidence."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from nhanes_sleep.ingestion import _atomic_write, _json_bytes
from nhanes_sleep.reporting import load

CSV_PAIRS = {
    "descriptive/estimates.csv": "phase5/estimates.csv",
    **{f"regression/{f}": f"phase6/{f}" for f in (
        "coefficients.csv", "diagnostics.csv", "joint.csv", "spline.csv", "spline_info.csv")},
    **{f"statistical_audit/{f}": f"phase7/{f}" for f in ("r_covariance.csv", "r_basis.csv")},
    **{f"sensitivity/{f}": f"phase8/{f}" for f in (
        "sensitivity.csv", "diagnostics.csv", "nonlinearity.csv", "margins.csv",
        "margin_covariance.csv", "selection.csv")},
}
PUBLISH_FILES = {
    "qc": ("source_manifest.json", "data_quality.json", "data_quality.md",
           "cohort.json", "cohort.md"),
    "descriptive": ("estimates.csv", "verification.json", "report.md", "prevalence.svg",
                    "benchmark.svg", "r_session.txt"),
    "regression": ("coefficients.csv", "diagnostics.csv", "joint.csv", "spline.csv",
                   "spline_info.csv", "verification.json", "forest.svg", "spline.svg",
                   "report.md", "r_session.txt"),
    "statistical_audit": ("audit.json", "audit.md", "r_covariance.csv", "r_basis.csv",
                          "replay.json"),
    "sensitivity": ("sensitivity.csv", "diagnostics.csv", "nonlinearity.csv", "margins.csv",
                    "margin_covariance.csv", "selection.csv", "verification.json",
                    "report.md", "forest.svg", "margins.svg"),
    "report": ("report.html", "report_manifest.json"),
}
ATOL = 1e-8
RTOL = 1e-6


def verify_files(root):
    expected = {f"{folder}/{name}" for folder, names in PUBLISH_FILES.items() for name in names}
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    actual.discard("workflow_verification.json")
    if actual != expected or any(p.is_symlink() for p in root.rglob("*")):
        raise ValueError("Unexpected, missing or linked publication files")
    return len(expected)


def compare_csv(live, frozen):
    a, b = [pd.read_csv(p, keep_default_na=False, na_values=[""]) for p in (live, frozen)]
    if a.shape != b.shape or list(a.columns) != list(b.columns):
        raise ValueError(f"CSV schema mismatch: {live.name}")
    maximum = 0.
    for col in a:
        if pd.api.types.is_numeric_dtype(a[col]) and pd.api.types.is_numeric_dtype(b[col]):
            av, bv = a[col].to_numpy(dtype=float), b[col].to_numpy(dtype=float)
            exact = (pd.api.types.is_integer_dtype(a[col]) and
                     pd.api.types.is_integer_dtype(b[col]))
            np.testing.assert_allclose(av, bv, atol=0 if exact else ATOL,
                                       rtol=0 if exact else RTOL, equal_nan=True,
                                       err_msg=f"{live.name}/{col}")
            delta = np.abs(av-bv)
            if np.isfinite(delta).any():
                maximum = max(maximum, float(np.nanmax(delta)))
        else:
            pd.testing.assert_series_equal(a[col], b[col], check_dtype=False, check_exact=True)
    return {"rows": len(a), "max_abs_numeric_difference": maximum}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(live, reference):
    count = verify_files(live)
    current, hashes = load(live, live=True)
    frozen, _ = load(reference)
    for key in ("quality", "cohort"):
        if current[key] != frozen[key]:
            raise ValueError(f"Frozen {key} evidence mismatch")
    sources = ("dataset", "sha256", "bytes", "rows", "column_names")
    for a, b in zip(current["sources"]["datasets"], frozen["sources"]["datasets"], strict=True):
        if any(a[k] != b[k] for k in sources):
            raise ValueError("Frozen source mismatch")
    if current["audit"]["coefficient_count"] != 64 or current["sens_check"]["contrasts"] != 32:
        raise ValueError("Incomplete independent audit")
    comparisons = {name: compare_csv(live/name, reference/old)
                   for name, old in CSV_PAIRS.items()}
    manifest = read_json(live/"report/report_manifest.json")
    digest = hashlib.sha256((live/"report/report.html").read_bytes()).hexdigest()
    if (manifest["mode"] != "live" or manifest["inputs"] != hashes or
            manifest["report_sha256"] != digest):
        raise ValueError("Report manifest mismatch")
    result = {"status": "pass", "publication_files": count,
              "aggregate_csv_comparisons": comparisons,
              "absolute_tolerance": ATOL, "relative_tolerance": RTOL,
              "source_count": len(current["sources"]["datasets"]),
              "cohort_sha256": current["cohort"]["output"]["sha256"],
              "report_sha256": digest, "report_inputs": len(hashes)}
    _atomic_write(live/"workflow_verification.json", _json_bytes(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.live, args.reference), sort_keys=True))


if __name__ == "__main__":
    main()
