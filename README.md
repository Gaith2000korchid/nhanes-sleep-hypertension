# Sleep duration and hypertension in US adults

A reproducible, cross-sectional epidemiological analysis of public NHANES 2017–2018 data.

**Status: Phase 12 technical gates validated; optional dashboard security reserve and final audit pending.**

## Research question

Is usual sleep duration associated with prevalent hypertension among US adults after adjustment for demographic and socioeconomic characteristics?

## Planned approach

- Download and document official CDC/NCHS public-use files; merge participants by `SEQN`.
- Derive sleep and hypertension variables using documented codebook rules and explicit missing-data handling.
- Estimate weighted prevalence and adjusted odds ratios, accounting for the NHANES complex sampling design.
- Produce reproducible tables, figures, a scientific report and an exploratory Streamlit application.
- Package the workflow using Python, R (survey inference), Nextflow, Jupyter and Docker; validate using automated tests.

This observational analysis will estimate associations, not causal effects or individual clinical risk.

## Data and methods sources

- [NHANES 2017–2018 data](https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Component=Questionnaire&CycleBeginYear=2017)
- [NHANES weighting tutorial](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx)
- [NHANES variance estimation tutorial](https://wwwn.cdc.gov/nchs/nhanes/tutorials/VarianceEstimation.aspx)

## Project ownership

Personal research project maintained by Gaith Korchid. Methods, results, limitations and reproducibility checks are documented in the repository.

## Developer quickstart

From the repository root with uv installed:

```bash
uv sync --locked
uv run --locked nhanes-sleep validate-config
uv run --locked pytest -q
uv run --locked ruff check .
```

The CLI validates protocol v0.2, downloads and verifies sources, constructs the cohort and runs descriptive and regression analyses. The committed uv.lock records the resolved dependency set; CI verifies it and runs checks using explicit Python 3.12 and 3.13 targets. See [progress](PROGRESS.md) and [analysis protocol](docs/statistical_analysis_plan.md).

## Acquire the official NHANES source files

```bash
uv run --locked nhanes-sleep ingest --reference-manifest docs/evidence/nhanes_2017_2018_manifest.json
uv run --locked nhanes-sleep ingest --offline --reference-manifest docs/evidence/nhanes_2017_2018_manifest.json
```

See the [ingestion documentation](docs/ingestion.md) for the cache, provenance, reference-manifest checks and data boundaries.

First real acquisition: [CI run 6](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51177499874), six official XPT files, 9,665,440 bytes, and exact offline manifest replay. The [source snapshot](docs/evidence/nhanes_2017_2018_manifest.json) records observed source hashes and schemas. The 45,708 cumulative file rows are not distinct respondents; 9,254 demographic records precede analytic inclusion/exclusion.

## Raw data quality and merge

```bash
uv run --locked nhanes-sleep quality
```

This offline step verifies the frozen source snapshot and keeps all demographic records. The merged participant-level CSV remains ignored; only aggregate quality evidence is published. See [data quality documentation](docs/data_quality.md).

The quality gate additionally checks CDC codebook counts for MEC examination weights and restores the exact known SAS XPT zero decoding artifact (with correction counts reported). This does not change the original source files or apply clinical recodes.

Verified Phase 3 evidence ([CI run 13](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51191822935)): 9,254 unique demographic records, 32 columns (27 selected source variables including SEQN and five flags), zero lost records, duplicate keys or orphan keys. All six source records are present for 5,828 respondents; this is not the analytic sample. Read the [aggregate quality report](docs/evidence/phase3_data_quality.md) and [machine-readable evidence](docs/evidence/phase3_data_quality.json). The merged CSV is not published.

## Construct the analytic domains

```bash
uv run --locked nhanes-sleep cohort
```

This step verifies the Phase 3 merged input, derives clinical variables and retains the full demographic spine with explicit survey-domain flags. See [cohort methods](docs/cohort.md). No population prevalence or associations are estimated yet.

Verified Phase 4 ([CI run 16](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51193674254)): full 9,254-row dataset retained, 8,704 design-eligible records, 5,265 examined adults aged 20+, 4,315 primary complete cases, 4,262 extended complete cases. All counts are unweighted and are not prevalence estimates. See the [cohort flow and aggregate report](docs/evidence/phase4_cohort.md) and [JSON evidence](docs/evidence/phase4_cohort.json).

## Weighted descriptive analysis (Phase 5)

Install R 4.5.2 and survey 4.5; see [descriptive methods](docs/descriptive.md). After the cohort step, run `uv run --locked nhanes-sleep describe`. This produces aggregate Table 1, prevalence estimates, CDC comparison and SVG figures. R survey supplies design-based inference and Python independently validates estimates and standard errors. No regression yet.

Verified Phase 5 ([CI run 19](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51197555398)): 91 aggregate estimates and Taylor standard errors independently checked against Python. Primary complete-case weighted hypertension prevalence 48.94% (95% CI 46.12–51.77); short sleep 50.40%, reference 47.36%, long 56.10%. These are unadjusted descriptive estimates, not evidence of causation or a statistically significant contrast. Approximate CDC benchmark: crude 48.26% vs 48.2% published; age-standardized 45.55% vs 45.4%. See [full Table 1 and report](docs/evidence/phase5/report.md), [aggregate estimates](docs/evidence/phase5/estimates.csv), [verification](docs/evidence/phase5/verification.json) and [R session](docs/evidence/phase5/r_session.txt).

![Weighted hypertension prevalence by sleep](docs/evidence/phase5/prevalence.svg)

![Comparison with CDC benchmark](docs/evidence/phase5/benchmark.svg)

## Survey-weighted regression (Phase 6)

Run `uv run --locked nhanes-sleep regress` after cohort construction. See [methods](docs/regression.md) for M0–M4, model diagnostics and pointwise spline contrasts.

Verified Phase 6 ([CI run 22](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51199435101)): primary M2 short vs reference OR 0.997 (95% CI 0.831–1.195; p=0.9706), long vs reference OR 1.153 (0.804–1.654; p=0.4128); global sleep Wald p=0.6808. No statistically significant association detected in this model; this does not establish equivalence or absence of an effect. M3 has 16 coefficients and zero residual design df; its design-df inference is exploratory. M4 global sleep p=0.6220; not a formal test of nonlinearity. See [regression report](docs/evidence/phase6/report.md), [diagnostics](docs/evidence/phase6/diagnostics.csv), [all coefficients](docs/evidence/phase6/coefficients.csv), and [verification](docs/evidence/phase6/verification.json).

![Forest plot of sleep contrasts](docs/evidence/phase6/forest.svg)

![M4 natural spline odds ratios relative to 8 hours](docs/evidence/phase6/spline.svg)

## Independent statistical audit (Phase 7)

`uv run --locked python -m nhanes_sleep.statistical_audit` checks the full survey covariance, coefficient inference, Wald tests and spline contrasts against Phase 6 evidence. See [audit methods](docs/statistical_audit.md).

Verified Phase 7 ([CI run 26](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51304200536)): six models, 64 coefficients, 824 covariance matrix entries and 43 spline contrasts passed the independent Python audit. Maximum absolute differences: covariance 1.88e-13, coefficient inference 1.03e-12, joint Wald tests 3.44e-14, spline inference 2.41e-13. Python independently reconstructs the GLM stored working-weight convention; exact-limit covariance discrepancy is separately recorded, at most 2.96e-7. The published Phase 6 estimates are unchanged. See [audit report](docs/evidence/phase7/audit.md), [machine-readable audit](docs/evidence/phase7/audit.json), and [cross-run replay](docs/evidence/phase7/replay.json). M3 remains exploratory with zero residual df; numerical agreement does not establish a causal or externally validated association.

## Sensitivity and marginal prevalence (Phase 8)

Run `uv run --locked python -m nhanes_sleep.sensitivity` after cohort construction. See [methods](docs/sensitivity.md).

Verified Phase 8 ([CI run 30](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51311088787)): 16 models, 32 sleep contrasts, separate nonlinear Wald test (p=0.4411), adjusted marginal prevalence short 48.64%, reference 48.70%, long 51.44%. The primary result is unchanged. Long weekend sleep has nominal p=0.0482, but residual-df p=0.1206; exploratory and uncorrected for multiplicity, not robust evidence. Available-case unadjusted long sleep also reaches nominal p=0.0490, but not with residual df. See [report](docs/evidence/phase8/report.md), [methods](docs/sensitivity.md), and [verification](docs/evidence/phase8/verification.json).

![Sensitivity forest plot](docs/evidence/phase8/forest.svg)

![Adjusted prevalence](docs/evidence/phase8/margins.svg)

## Scientific report (Phase 9)

`uv run --locked python -m nhanes_sleep.reporting` generates a standalone English HTML report from the audited aggregate snapshot. See [reporting methods](docs/reporting.md). Use `--live` after executing the analytical pipeline.

Verified Phase 9 ([CI run 32](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51313851487)): [standalone scientific HTML report](docs/evidence/phase9/report.html) and [input/output fingerprint manifest](docs/evidence/phase9/report_manifest.json). Download the HTML and open it locally; GitHub's source viewer does not render arbitrary HTML. Both snapshot and live modes reproduced byte-identical reports in their respective runner. 135 Python tests passed on each interpreter. No prior statistical results changed.

## Research dashboard (Phase 10)

Explore only verified aggregate estimates locally:

```bash
uv sync --locked --no-dev --group dashboard
uv run --locked --no-dev --group dashboard streamlit run app.py
```

Seven views cover cohort, prevalence, Table 1, regression, spline, sensitivity, predictive margins and provenance. Filters select existing estimates, not refits. See [dashboard documentation](docs/dashboard.md). No participant records or R installation needed.

Verified Phase 10 ([CI run 35](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51319710646)): 149 Python tests on both interpreters, including 14 application tests; actual Streamlit server returned HTTP 200 on its health and root endpoints. All 22 aggregate inputs and the report match the published manifest. All 38 previous evidence blobs remain unchanged. See [verification record](docs/evidence/phase10/verification.json). The app is run locally; no public hosting or pixel-level browser review has been performed.

## Containerized workflow (Phase 11)

```bash
docker build --platform linux/amd64 -t nhanes-sleep:phase11 .
NXF_VER=25.10.1 nextflow run main.nf -profile docker --outdir results/nextflow
```

See [workflow documentation](docs/workflow.md) for version locks, offline inputs, cache, aggregate publication and execution checks. The workflow retains individual data only in the local work directory.

Verified Phase 11 ([CI run 42](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51350705188)): full Docker build, ten locked R packages, eight Nextflow processes on real official data, all eight cached on resume, and identical publication hashes after resume. See [workflow verification](docs/evidence/phase11/workflow_verification.json) and [cache verification](docs/evidence/phase11/resume.json). All 14 aggregate CSV comparisons passed; maximum absolute numeric difference 1.00e-11. 153 tests passed on each Python interpreter. Owner-supplied [local WSL reproduction record](docs/evidence/phase11/local_wsl.json) confirms all eight processes, eight cache hits and 39 unchanged publication hashes; the offline Nextflow path was verified in Phase 12.

## Tests, offline execution and security (Phase 12)

169 tests passed on Python 3.12 and 3.13. Test-only coverage 66.87%; real-data execution coverage 72.67%; combined statement/branch coverage 90.68% using native coverage.py data combination. The online workflow, resume, fresh network-disabled offline workflow and missing/corrupt cache rejection passed. All 42 previous evidence files and six scientific Python runtime lock entries are unchanged. The optional dashboard was updated after the advisory scan (46 to one remaining unpatched Pillow advisory; no known advisories detected in the six scientific Python runtime packages). Do not expose the dashboard publicly. See [Phase 12 methods and evidence](docs/phase12.md), [coverage](docs/evidence/phase12/coverage_combined.json), [offline verification](docs/evidence/phase12/offline_verification.json), and [CI #51](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51363035717). These checks do not constitute a comprehensive security certification or clinical validation.
