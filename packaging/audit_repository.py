"""Audit repository boundaries and preservation of existing scientific evidence."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath

BASELINE = "c1285266a125595a7a7f2aedfea8c50df80efb57"
FINAL_EVIDENCE_BASELINE = "19119f20bd70b8abcaa88cd4e988e91e3dfeebcf"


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
        or path in {"PROJECT_PLAN.md", "configs/analysis.yaml",
                    "packaging/r-lock.json", "packaging/base-images.json"}
    )


def allowed(path):
    p = PurePosixPath(path)
    if p.parts[0] in {"data", "results", "work", ".venv"} or p.parts[0].startswith(".nextflow"):
        return False
    if p.name.startswith(".env") and p.name != ".env.example":
        return False
    if p.suffix.lower() in {".pem", ".key", ".p12", ".pfx", ".xpt", ".parquet", ".rds", ".rdata"}:
        return False
    if p.suffix.lower() in {".csv", ".tsv"}:
        return path.startswith("docs/evidence/") or path == "packaging/r-versions.tsv"
    return True


def runtime_projection(lock):
    packages = {p["name"]: p for p in lock["package"]}
    if len(packages) != len(lock["package"]):
        raise ValueError("Ambiguous lock package names")
    project = packages["nhanes-sleep-hypertension"]
    roots = project["dependencies"]
    pending = [d["name"] for d in roots]
    result = {}
    while pending:
        name = pending.pop()
        if name not in result:
            package = packages[name]
            result[name] = package
            pending.extend(d["name"] for d in package.get("dependencies", []))
    return {"requires_python": lock["requires-python"], "roots": roots,
            "requires_dist": project["metadata"]["requires-dist"], "packages": result}


def audit():
    baseline = {p: v for p, v in tree(BASELINE).items() if protected(p)}
    current = tree("HEAD")
    final_evidence = {p: v for p, v in tree(FINAL_EVIDENCE_BASELINE).items()
                      if p.startswith("docs/evidence/")}
    if any(current.get(p) != v for p, v in final_evidence.items()):
        raise ValueError("Final audit evidence changed")
    if any(current.get(p) != v for p, v in baseline.items()):
        raise ValueError("Protected historical evidence, code or lock changed")
    original_lock = tomllib.loads(git("show", BASELINE + ":uv.lock").decode())
    current_lock = tomllib.loads(Path("uv.lock").read_text())
    old_runtime = runtime_projection(original_lock)
    if runtime_projection(current_lock) != old_runtime:
        raise ValueError("Scientific runtime lock entries changed")
    old_tree = tree(BASELINE)
    if any(p.endswith((".csv", ".tsv")) and p not in old_tree for p in current):
        raise ValueError("New tabular artifact requires explicit policy review")
    if any(not allowed(p) or v[0] == "120000" for p, v in current.items()):
        raise ValueError("Unexpected tracked data, credential-type file or link")
    evidence = sum(p.startswith("docs/evidence/") for p in baseline)
    return {"status": "pass", "baseline": BASELINE, "protected_paths": len(baseline),
            "preserved_evidence_files": evidence, "forbidden_tracked_paths": 0,
            "final_evidence_files_preserved": len(final_evidence),
            "tracked_symlinks": 0,
            "scientific_lock_entries_preserved": sorted(old_runtime["packages"])}


if __name__ == "__main__":
    result = audit()
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("REPOSITORY_BOUNDARY_PASS", result["preserved_evidence_files"])
