"""Resolve exact CRAN source archives; emit a checksummed dependency inventory."""

import csv
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path

ROOT = "https://cran.r-project.org/src/contrib"


def resolve(versions):
    packages = []
    for row in versions:
        name, version = row["package"], row["version"]
        filename = f"{name}_{version}.tar.gz"
        urls = [f"{ROOT}/{filename}", f"{ROOT}/Archive/{name}/{filename}"]
        for url in urls:
            try:
                with urllib.request.urlopen(url, timeout=90) as response:
                    data = response.read()
                break
            except urllib.error.HTTPError as exc:
                if exc.code != 404:
                    raise
        else:
            raise RuntimeError(f"No source archive for {name} {version}")
        packages.append({**row, "url": url, "sha256": hashlib.sha256(data).hexdigest(),
                         "bytes": len(data)})
    return {"r_version": "4.5.2", "packages": packages}


if __name__ == "__main__":
    with Path("packaging/r-versions.tsv").open() as handle:
        lock = resolve(csv.DictReader(handle, delimiter="\t"))
    Path("packaging/r-lock.json").write_text(json.dumps(lock, indent=2)+"\n")
