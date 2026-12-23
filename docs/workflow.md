# Phase 11 — containerized scientific workflow

## Requirements and reproducible execution

Linux/amd64 (on Windows, use WSL2 and Docker Desktop with WSL integration), Docker, Java 17+ and Nextflow 25.10.1. The analysis runtime contains Python 3.12.12, uv 0.10.0, R 4.5.2 and ten checksummed CRAN source packages. Both Docker bases are pinned by digest in the Dockerfile and packaging/base-images.json. Python runtime dependencies come from uv.lock, without dashboard or test dependencies. R packages are installed from the exact archive bytes in packaging/r-lock.json and loaded namespace and recursive installation dependency closure are checked. R base/system libraries are inherited from the immutable Rocker image; the built image is not claimed to be bit-identical across builds.

```bash
docker build --platform linux/amd64 -t nhanes-sleep:phase11 .
NXF_VER=25.10.1 nextflow run main.nf -profile docker \
  --image nhanes-sleep:phase11 --outdir results/nextflow \
  -work-dir work/nextflow -with-trace results/nextflow/trace.tsv
```

Create results/nextflow before requesting a trace there. For changed code/dependency images use a new image tag; do not reuse a mutable image tag with a stale cache. Resume the same command with -resume, retaining .nextflow and work/nextflow. Use --raw_cache /absolute/path/to/validated/cache to read the six XPT files and their metadata sidecars without CDC access; online is default. Input hashes must match the frozen cycle. The offline option does not download data; building the container still needs package access.

## DAG

ACQUIRE → QUALITY → COHORT → DESCRIBE → REGRESS → AUDIT → SENSITIVITY → REPORT.

Each stage receives source, relevant configuration, references, and upstream files through Nextflow channels. Deep cache hashes the staged inputs. Tasks copy inputs into isolated working directories. Report publishes only an explicit allowlist of aggregate artifacts to results/nextflow/publication; raw XPTs, merged data and cohort stay in work directories (not encrypted; restrict access and do not upload them). Final verification compares every aggregate CSV reference numerically (1e-8 absolute, 1e-6 relative, exact integer counts and labels), checks cohort/QC and source hashes, and validates the fresh report manifest. Existing stricter phase-specific audit gates remain active. Acquisition timestamps and R session details can differ across environments. All published findings are unchanged.

CI builds the pinned image, executes all eight tasks on official data, verifies the aggregate publication, reruns with -resume, checks eight CACHED statuses and identical publication hashes. No image push, registry release, or public deployment. Streamlit stays a separate optional Python group.

Nextflow reference: https://www.nextflow.io/docs/latest/process.html ; cache and resume: https://www.nextflow.io/docs/latest/cache-and-resume.html .

## Build correction

CI #39 and a local WSL build failed because the original R lock missed three installation dependencies of survey (minqa, numDeriv and RcppArmadillo). Their exact versions match the successful non-container CI installation. The replacement lock includes ten packages; resolution run 51346796646 verified all seven original archive hashes remained identical. Container execution acceptance still requires a successful full CI run.

CI #41 installed all ten R packages but failed the library-location gate. R_LIBS, R_LIBS_USER and R_LIBS_SITE now prioritize the locked library; installation and verification are separate Docker layers. The verifier retains exact package versions, path and recursive dependency checks.
