# Sleep duration and hypertension in US adults

A reproducible, cross-sectional epidemiological analysis of public NHANES 2017–2018 data.

**Status: data acquisition implementation (phase 2). No analytical results have been produced or validated yet.**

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

Personal portfolio project maintained by Gaith Korchid. AI-assisted development is used; scientific decisions, implementation and results require review and verification.

## Developer quickstart

From the repository root with uv installed:

```bash
uv sync --locked
uv run --locked nhanes-sleep validate-config
uv run --locked pytest -q
uv run --locked ruff check .
```

The CLI validates protocol v0.2 and downloads/verifies the official raw sources; it does not yet run a statistical analysis. The committed uv.lock records the resolved dependency set; CI verifies it and runs checks using explicit Python 3.12 and 3.13 targets. See [progress](PROGRESS.md) and [analysis protocol](docs/statistical_analysis_plan.md).

## Acquire the official NHANES source files

```bash
uv run --locked nhanes-sleep ingest
uv run --locked nhanes-sleep ingest --offline
```

See the [ingestion documentation](docs/ingestion.md) for the cache, provenance, reference-manifest checks and data boundaries.
