"""Install exact checksummed R source packages and verify loaded dependency closure."""

import hashlib
import json
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path


def download(entry, directory):
    name, version = entry["package"], entry["version"]
    filename = f"{name}_{version}.tar.gz"
    archived = f"https://cran.r-project.org/src/contrib/Archive/{name}/{filename}"
    for url in dict.fromkeys((entry["url"], archived)):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                data = response.read()
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
    else:
        raise ValueError(f"Missing locked archive: {name}")
    if len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"R archive integrity mismatch: {name}")
    path = directory/filename
    path.write_bytes(data)
    return path


def install(lock):
    if lock["r_version"] != "4.5.2":
        raise ValueError("Unexpected R version")
    subprocess.run(["Rscript", "-e", 'stopifnot(getRversion()=="4.5.2")'], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        for entry in lock["packages"]:
            path = download(entry, Path(tmp))
            subprocess.run(["R", "CMD", "INSTALL", "--library=/opt/r-library", str(path)],
                           check=True)
    names = ",".join(json.dumps(p["package"]) for p in lock["packages"])
    versions = ",".join(json.dumps(p["version"]) for p in lock["packages"])
    script = f"""
    names <- c({names})
    versions <- c({versions})
    for (i in seq_along(names)) {{
      stopifnot(packageVersion(names[i]) == package_version(versions[i]))
      stopifnot(startsWith(find.package(names[i]), "/opt/r-library/"))
    }}
    library(survey)
    base <- rownames(installed.packages(priority="base"))
    dependency_db <- installed.packages()
    required <- unique(unlist(tools::package_dependencies(
      "survey", db=dependency_db, which=c("Depends","Imports","LinkingTo"),
      recursive=TRUE)))
    extra <- setdiff(c(loadedNamespaces(),required), c("R",base,names))
    if (length(extra)) stop("Unlocked R dependencies: ",paste(extra,collapse=", "))
    print(sessionInfo())
    cat("R_LOCK_VERIFIED", length(names), "\\n")
    """
    subprocess.run(["Rscript", "-e", script], check=True)


if __name__ == "__main__":
    install(json.loads(Path(sys.argv[1]).read_text()))
