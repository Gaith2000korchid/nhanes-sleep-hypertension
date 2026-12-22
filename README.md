# Sleep duration and hypertension in US adults

A reproducible, cross-sectional epidemiological analysis of public NHANES 2017–2018 data.

**Status: protocol development. No analytical results have been produced or validated yet.**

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
