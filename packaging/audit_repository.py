"""Audit repository boundaries and preservation of existing scientific evidence."""

import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

BASELINE = "c1285266a125595a7a7f2aedfea8c50df80efb57"


def git(*args):
    return subprocess.check_output(["git", *args])


def tree(ref):
    result = {}
    for entry in git("ls-tree", "-r", "-z", ref).decode().split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            mode, kind, digest = meta.split()
            result[path] = (mode, kind, digest)
    return result


def protected(path):
    return (
        path.startswith(("docs/evidence/", "analysis/"))
        or path in {"PROJECT_PLAN.md", "configs/analysis.yaml", "uv.lock"}
    )


def allowed(path):
    p = PurePosixPath(path)
    if p.parts[0] in {"data", "results", "work", ".nextflow", ".venv"}:
        return False
    if p.name.startswith(".env") and p.name != ".env.example":
        return False
    if p.suffix.lower() in {".pem", ".key", ".p12", ".pfx", ".xpt", ".parquet", ".rds", ".rdata"}:
        return False
    if p.suffix.lower() in {".csv", ".tsv"}:
        return path.startswith("docs/evidence/") or path == "packaging/r-versions.tsv"
    return True


def audit():
    baseline = {p: v for p, v in tree(BASELINE).items() if protected(p)}
    current = tree("HEAD")
    if any(current.get(p) != v for p, v in baseline.items()):
        raise ValueError("Protected historical evidence, code or lock changed")
    if any(not allowed(p) or v[0] == "120000" for p, v in current.items()):
        raise ValueError("Unexpected tracked data, credential-type file or link")
    evidence = sum(p.startswith("docs/evidence/") for p in baseline)
    return {"status": "pass", "baseline": BASELINE, "protected_paths": len(baseline),
            "preserved_evidence_files": evidence, "forbidden_tracked_paths": 0,
            "tracked_symlinks": 0}


if __name__ == "__main__":
    result = audit()
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("REPOSITORY_BOUNDARY_PASS", result["preserved_evidence_files"])
