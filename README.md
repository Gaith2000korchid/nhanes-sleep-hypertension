# Sleep duration and hypertension in US adults

**Reproducible epidemiology · Complex survey inference · Scientific data engineering**

A personal research portfolio project using the public NHANES 2017–2018 survey. It combines a transparent epidemiological analysis with a reproducible Python/R workflow, from official source files to audited aggregate results.

**Status (23 December 2026): scientific portfolio finalized; security review remains open for the optional local dashboard and unpatched Linux advisories.** This is not a peer-reviewed study, a clinical tool or a predictive model.

[Scientific report (HTML)](docs/evidence/phase9/report.html) · [Final audit](docs/final_audit.md) · [Analysis protocol](docs/statistical_analysis_plan.md) · [Execution guide](docs/workflow.md) · [CI #52](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51364076658)

## Research question and main result

Is usual weekday/workday sleep duration associated with prevalent hypertension in adults aged 20 or older, after adjustment for demographic and socioeconomic characteristics?

| Primary M2 contrast (reference: 7–9 h) | Adjusted prevalence OR | 95% CI | p |
| --- | ---: | --- | ---: |
| Short sleep (<7 h) | 0.997 | 0.831–1.195 | 0.9706 |
| Long sleep (>9 h) | 1.153 | 0.804–1.654 | 0.4128 |

Global sleep Wald p = 0.6808. No statistically significant association was detected in the primary adjusted model. This does not establish equivalence, absence of association or a causal effect. Estimates are prevalence odds ratios, not risk ratios.

![Survey-weighted regression forest plot](docs/evidence/phase6/forest.svg)

## Data and methods

- Six official CDC/NCHS SAS transport files: DEMO_J, SLQ_J, BPX_J, BPQ_J, BMX_J and SMQ_J.
- 9,254 demographic records retained; 8,704 design-eligible records; 5,265 adults aged 20+ in the design; 4,315 primary complete cases (2,421 observed hypertension cases).
- Sleep is derived from reported usual sleep and wake times, not objective 24-hour sleep duration. Censored endpoints are retained for categories but excluded from continuous analyses.
- Hypertension: mean valid paired systolic BP ≥130 mmHg, mean diastolic BP ≥80 mmHg, or current antihypertensive medication; the primary rule requires usable BP and determinable medication status.
- Survey design: MEC weights, 15 strata, 30 nested PSUs, Taylor linearization and domain analysis. Primary M2 adjusts for age, sex, education, income-to-poverty ratio and race/Hispanic origin; BMI and smoking are extended exploratory adjustment.
- R survey-weighted quasibinomial regression, natural splines, 16 sensitivity variants and standardized predictive margins; independent NumPy/Python numerical checks.

Weighted hypertension prevalence in the primary complete-case domain: **48.94% (95% CI 46.12–51.77)**. A separate age-18+ comparison gives crude 48.26% and age-standardized 45.55%, versus NCHS 48.2% and 45.4%. This is an approximate same-cycle benchmark, not external replication.

![Weighted hypertension prevalence](docs/evidence/phase5/prevalence.svg)

## Architecture

```mermaid
flowchart TD
    A["CDC XPT files + SHA-256"] --> B["ACQUIRE"]
    B --> C["QUALITY: schema / joins"]
    C --> D["COHORT: clinical rules / domains"]
    D --> E["DESCRIBE: weighted estimates"]
    E --> F["REGRESS: R survey"]
    F --> G["AUDIT: independent Python"]
    G --> H["SENSITIVITY: alternate models"]
    H --> I["REPORT: verified aggregate publication"]
    I --> J["HTML report"]
    K["Frozen aggregate evidence"] --> L["Read-only Streamlit dashboard"]
```

Nextflow DSL2 orchestrates the eight tasks using an isolated Docker runtime. Python handles ingestion, QC, cohort derivation, numerical verification and reporting; R handles survey inference. The dashboard reads frozen aggregate evidence, not live participant data or freshly fitted models.

## Reproduce the analysis

Requirements: Linux/amd64 or Windows WSL2 with Docker integration, Java 17+ (CI uses 21), Nextflow **25.10.1**. The image pins Python 3.12.12, R 4.5.2, ten checksummed CRAN packages and base image digests. The build requires network access. The security review adds a signed Ubuntu snapshot (20261223T000000Z), removes unused kernel headers after compilation and verifies both package-inventory hashes. Two independent pruned candidates passed scientific reproduction. See [security review](docs/security_review.md).

From the repository root:

```bash
docker build --platform linux/amd64 -t nhanes-sleep:phase13 .
mkdir -p results/final-online
NXF_VER=25.10.1 nextflow run main.nf -profile docker \
  --image nhanes-sleep:phase13 --outdir results/final-online \
  -work-dir work/final-online -with-trace results/final-online/trace-first.tsv
```

Open `results/final-online/publication/report/report.html` and inspect `workflow_verification.json` in the same publication directory. The status must be `pass`. Rerun the same command with `-resume` and a different trace filename to reuse all eight tasks. Retain the work directory and Nextflow cache; use a new image tag when rebuilding a changed environment.

For a fresh, network-disabled run, provide a verified cache directory containing exactly six XPT files and six metadata sidecars:

```bash
mkdir -p results/final-offline
NXF_OFFLINE=true NXF_VER=25.10.1 nextflow run main.nf -profile docker_offline \
  --image nhanes-sleep:phase13 --raw_cache /absolute/path/to/validated/cache \
  --outdir results/final-offline -work-dir work/final-offline \
  -with-trace results/final-offline/trace.tsv
```

Replace the placeholder path with your cache. See [workflow guide](docs/workflow.md) and [ingestion guide](docs/ingestion.md). Offline execution is not an offline installation or image build.

## Explore the results

The standalone [HTML report](docs/evidence/phase9/report.html) can be downloaded and opened in a browser. It is the immutable Phase 9 report: its historical note about the then-incomplete R lock was superseded by Phase 11's pinned container environment.

Optional local dashboard (uv required):

```bash
uv sync --locked --no-dev --group dashboard
uv run --locked --no-dev --group dashboard streamlit run app.py
```

Seven views provide descriptive estimates, regression, splines, sensitivity analyses, margins and provenance. Use trusted aggregate files only and keep the service on loopback. One advisory remains in optional Pillow with no listed fix in the recorded scan; do not deploy publicly. The default scientific/developer installation does not include Pillow or Streamlit; install the dashboard group only when needed.

## Validation and evidence

| Check | Verified result |
| --- | --- |
| Python tests / Ruff | 169 tests on each of Python 3.12 and 3.13; lint passed |
| Python coverage | 66.87% test-only; 72.67% real-data; 90.68% combined statement/branch |
| Independent statistical checks | 91 descriptive estimates; 64 coefficients, 824 covariance entries, 43 spline contrasts; 32 sensitivity contrasts |
| Full pipeline | Eight online tasks, eight cache hits, eight fresh offline tasks |
| Offline failure handling | Missing sidecar and corrupt XPT rejected without publication |
| Numerical reproduction | 14 aggregate CSV comparisons passed; maximum absolute difference 1.00e-11 |
| Local WSL | Owner-supplied logs: 64 s, eight tasks, eight cache hits, 39 unchanged publication hashes |
| CI | [Run 51](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51363035717) and [run 52](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51364076658): 8/8 jobs each |

Coverage is not scientific validity and is limited to the instrumented Python package. Numerical agreement is not a claim of byte-identical HTML across machines. The remaining dashboard and Linux advisories, secret-scan review and mitigation limits are recorded in [security review](docs/security_review.md).

## Repository guide

| Area | Files |
| --- | --- |
| Source and protocol | [Data dictionary](docs/data_dictionary.md), [literature review](docs/literature_review.md), [analysis plan](docs/statistical_analysis_plan.md), [source manifest](docs/evidence/nhanes_2017_2018_manifest.json) |
| QC and cohort | [QC methods](docs/data_quality.md), [cohort methods](docs/cohort.md), [cohort evidence](docs/evidence/phase4_cohort.md) |
| Analysis | [Descriptive](docs/evidence/phase5/report.md), [regression](docs/evidence/phase6/report.md), [independent audit](docs/evidence/phase7/audit.md), [sensitivity](docs/evidence/phase8/report.md) |
| Software | `src/nhanes_sleep/`, `analysis/`, `main.nf`, `Dockerfile`, `tests/` |
| Reproduction | [Workflow](docs/workflow.md), [WSL evidence](docs/evidence/phase11/local_wsl.json), [coverage and integrity](docs/phase12.md) |
| Audit trail | [Project plan](PROJECT_PLAN.md), [progress](PROGRESS.md), [final audit](docs/final_audit.md) |

Developer checks:

```bash
uv sync --locked
uv run --locked nhanes-sleep validate-config
uv run --locked pytest -q
uv run --locked ruff check .
# Full suite, including the optional dashboard:
uv sync --locked --group dashboard
uv run --locked --group dashboard pytest -q
```

## Limitations and responsible reuse

Single cross-sectional cycle; self-reported sleep interval, one BP examination visit, possible reverse causation, residual confounding and complete-case selection bias. M2 has only three residual design degrees of freedom; M3 has zero and rank-deficient covariance, so its inference remains exploratory. Sensitivity analyses are not multiplicity-corrected. No independent cohort validation, prospective prediction, clinical deployment or external peer review was performed.

Only aggregate artifacts are tracked and published. Public-use respondent-level source and derived data stay in ignored local work/data directories; no claim of anonymization beyond the source release or comprehensive security certification. No software license has been selected; do not assume an open-source license. Jupyter notebooks were not delivered; the CLI, report and dashboard are the implemented interfaces.

Maintainer: **Gaith Korchid**. Methods, results, limitations and reproducibility checks are documented in the repository.

### Sources

- [NHANES 2017–2018 public data](https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Component=Questionnaire&CycleBeginYear=2017)
- [CDC sleep codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SLQ_J.htm)
- [NHANES weighting](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx) and [variance estimation](https://wwwn.cdc.gov/nchs/nhanes/tutorials/varianceestimation.aspx)
- [NCHS Data Brief 364](https://www.cdc.gov/nchs/products/databriefs/db364.htm), April 2020.
