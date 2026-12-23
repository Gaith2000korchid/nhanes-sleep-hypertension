# Phase 11 — containerized scientific workflow

## Requirements and reproducible execution

Linux/amd64 (on Windows, use WSL2 and Docker Desktop with WSL integration), Docker, Java 17+ and Nextflow 25.10.1. The analysis runtime contains Python 3.12.12, uv 0.10.0, R 4.5.2 and ten checksummed CRAN source packages. Both Docker bases are pinned by digest in the Dockerfile and packaging/base-images.json. Python runtime dependencies come from uv.lock, without dashboard or test dependencies. R packages are installed from the exact archive bytes in packaging/r-lock.json and loaded namespace and recursive installation dependency closure are checked. R base/system libraries are inherited from the immutable Rocker image; the built image is not claimed to be bit-identical across builds.

```bash
docker build --platform linux/amd64 -t nhanes-sleep:phase11 .
NXF_VER=25.10.1 nextflow run main.nf -profile docker \
  --image nhanes-sleep:phase11 --outdir results/nextflow \
  -work-dir work/nextflow -with-trace results/nextflow/trace.tsv
```

Create results/nextflow before requesting a trace there. For changed code/dependency images use a new image tag; do not reuse a mutable image tag with a stale cache. Resume the same command with -resume, retaining .nextflow and work/nextflow. Use -profile docker_offline with --raw_cache /absolute/path/to/validated/cache to read exactly the six XPT files and six metadata sidecars without CDC access; online is default. Input hashes must match the frozen cycle. The offline option does not download data; building the container still needs package access.

## DAG

ACQUIRE → QUALITY → COHORT → DESCRIBE → REGRESS → AUDIT → SENSITIVITY → REPORT.

Each stage receives source, relevant configuration, references, and upstream files through Nextflow channels. Deep cache hashes the staged inputs. Tasks copy inputs into isolated working directories. Report publishes only an explicit allowlist of aggregate artifacts to results/nextflow/publication; raw XPTs, merged data and cohort stay in work directories (not encrypted; restrict access and do not upload them). Final verification compares every aggregate CSV reference numerically (1e-8 absolute, 1e-6 relative, exact integer counts and labels), checks cohort/QC and source hashes, and validates the fresh report manifest. Existing stricter phase-specific audit gates remain active. Acquisition timestamps and R session details can differ across environments. All published findings are unchanged.

CI builds the pinned image, executes all eight tasks on official data, verifies the aggregate publication, reruns with -resume, checks eight CACHED statuses and identical publication hashes. No image push, registry release, or public deployment. Streamlit stays a separate optional Python group.

Nextflow reference: https://www.nextflow.io/docs/latest/process.html ; cache and resume: https://www.nextflow.io/docs/latest/cache-and-resume.html .

## Build correction

CI #39 and a local WSL build failed because the original R lock missed three installation dependencies of survey (minqa, numDeriv and RcppArmadillo). Their exact versions match the successful non-container CI installation. The replacement lock includes ten packages; resolution run 51346796646 verified all seven original archive hashes remained identical. Container execution was subsequently verified in CI #42.

CI #41 installed all ten R packages but failed the library-location gate. R_LIBS, R_LIBS_USER and R_LIBS_SITE now prioritize the locked library; installation and verification are separate Docker layers. The verifier retains exact package versions, path and recursive dependency checks.

## Verified execution

CI #42 (run 51350705188, job 158645610060) completed successfully on commit 1568a0cf47f525d6819d2ee6ea2c2e96c0ec8204. Python 3.12.12, R 4.5.2, all ten locked R packages (path and dependency closure), Nextflow 25.10.1; all eight processes completed and all eight cached on resume. Six source hashes, cohort hash, 14 aggregate CSV comparisons (maximum absolute difference 1.000444171950221e-11), 38 allowlisted outputs, 22 report inputs and 39 publication file hashes on resume verified. CI artifact 17671600193 contains 42 aggregate/trace files. Offline Nextflow raw-cache mode was not exercised in CI #42; local WSL reproduction was subsequently demonstrated; CLI offline acquisition was verified in Phase 2. No image registry release.

Evidence: [workflow verification](evidence/phase11/workflow_verification.json), [resume verification](evidence/phase11/resume.json), [CI #42](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51350705188), [aggregate artifact](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51350705188/artifacts/17671600193).

## Local WSL reproduction (owner-supplied logs)

[Local reproduction record](evidence/phase11/local_wsl.json): on 23 December 2026 the owner built the image, executed eight processes in 64 seconds, resumed with eight cache hits and verified all 39 publication hashes. All 14 numerical comparisons passed and the cohort hash matches CI. HTML hashes differ across environments. The record is a transcription of supplied terminal evidence, not a copy of independently retrieved local files.

## Phase 12 offline acceptance

After building the image and obtaining the verified six-source cache, run a fresh offline workflow (do not resume the online run):

```bash
mkdir -p results/offline
NXF_OFFLINE=true NXF_VER=25.10.1 nextflow run main.nf -profile docker_offline \
  --image nhanes-sleep:phase11 --raw_cache /absolute/path/to/validated/cache \
  --outdir results/offline -work-dir work/offline -with-trace results/offline/trace.tsv
```

The offline profile disables networking for the task containers and retains non-root UID, capability dropping and no-new-privileges. The seed must contain exactly six XPT files and six metadata sidecars. CI verified a fresh eight-task offline run, identical source manifest and cohort hash, all 14 CSV comparisons and rejection of missing/corrupt cache without publication. See [offline evidence](evidence/phase12/offline_verification.json), [negative checks](evidence/phase12/negative.json), [container controls](evidence/phase12/container_controls.json) and [Phase 12](phase12.md). The host and initial image build still require previously obtained software; offline workflow execution is not an offline build.

## Final audit confirmation

CI #51 and #52 both passed all eight jobs, including the complete connected execution, cache replay, network-disabled fresh offline execution, and rejection of missing/corrupt cache. Use a new image tag for the final revision as shown in the README. The owner-supplied local record remains Phase 11 evidence, not a local replay of Phase 12. See [final audit](final_audit.md).

## Additional runtime security update

The default Dockerfile now applies the verified signed Ubuntu snapshot update after compilation, with an exact package-inventory SHA-256 gate. Candidate run 51378183689 reproduced all 14 aggregate CSV comparisons and the cohort hash with the original Python/R versions. Rebuild under a new image tag. The original base-image digests and historical scientific records remain unchanged; the latest full main CI for the updated default is pending. The separate pruned-image candidate is not yet adopted. See [security review](security_review.md).

The pruned candidate was subsequently verified twice and promoted to the default Dockerfile. The scientific runtime versions and all reference outputs remain unchanged. The final package inventory is pinned by SHA-256. See the [security review](security_review.md) for the residual advisory risk and CI evidence.
