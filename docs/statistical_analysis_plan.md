# Statistical analysis plan (v0.2 — reviewed draft)

Date: 2026-12-22. Version 0.2 incorporates the targeted literature review and codebook mapping before analysis. Written before accessing participant-level outcomes or fitting models. This is a proposed protocol, not a registered study or a report of results. Record subsequent changes, rationale and date before rerunning analyses.

## 1. Objective and design

Cross-sectional secondary analysis of NHANES 2017–2018 public-use files. Estimate the association between usual weekday/workday sleep duration and prevalent hypertension in US civilian, noninstitutionalized adults aged 20 or older. Age 20 aligns with the adult education item (DMDEDUC2). The primary contrast is short versus reference sleep; long versus reference is secondary. Report estimates regardless of direction or significance. No causal, longitudinal or clinical prediction claims.

## 2. Source data and lineage

Use the single complete 2017–2018 cycle (J suffix); do not combine it with the overlapping 2017–March 2020 release. Use DEMO_J as the merge spine. All joins use SEQN, validate one-to-one keys, preserve demographic rows and report source matches. Record source URLs, dates, hashes, byte sizes, row counts and schema. Read official XPT files. Do not commit raw or participant-level derived records.

| File | Required variables | Purpose |
| --- | --- | --- |
| DEMO_J | SEQN, RIDAGEYR, RIAGENDR, RIDRETH3, DMDEDUC2, INDFMPIR, WTMEC2YR, SDMVSTRA, SDMVPSU, RIDSTATR, RIDEXPRG | demographics, covariates, design |
| SLQ_J | SEQN, SLD012, SLD013 | reported habitual sleep duration |
| BPX_J | SEQN, BPXSY1–4, BPXDI1–4 | examination BP (auscultatory protocol) |
| BPQ_J | SEQN, BPQ020, BPQ040A, BPQ050A | medication questionnaire and skip logic |
| BMX_J | SEQN, BMXBMI | BMI |
| SMQ_J | SEQN, SMQ020, SMQ040 | smoking |

For each variable verify target population, ranges, special codes and skip logic against its own codebook before implementing.

## 3. Population and survey design

Build the survey design from all eligible records with finite positive MEC weights and valid design identifiers, before defining adult and complete-case domains. Do not delete out-of-domain observations before design construction. Use WTMEC2YR, SDMVSTRA, SDMVPSU (PSUs nested within strata), Taylor linearization and design-based degrees of freedom. Report unweighted counts, weighted estimates and design-based uncertainty separately. Flag sparse domains, singleton PSUs, low degrees of freedom or unstable fits; do not silently substitute independent-sample inference. Report exclusions and missingness by reason, including pregnancy status as a sensitivity analysis (known pregnancy excluded there; not-observed status is not coded as negative).

## 4. Exposure

Primary: SLD012 (weekday/workday usual sleep interval), not objective sleep time or a diagnosis. Short <7 hours, reference 7–9 inclusive, long >9. Codes 2 and 14 represent <3 and >=14 hours respectively; they retain valid categories but are not exact continuous measurements. Continuous/spline sensitivity excludes these censored endpoints and reports the resulting domain. Secondary exposure: weekend/non-workday categories using SLD013. A 5:2 weighted weekly duration may be exploratory only, clearly labeled as an approximation and restricted to uncensored values.

## 5. Outcome

Prevalent hypertension: mean systolic BP >=130 mmHg OR mean diastolic BP >=80 mmHg OR current prescribed antihypertensive medication. Alternate threshold 140/90. Use BPX_J auscultatory measurements, including a fourth attempt where valid. Proposed primary rule: arithmetic means of valid positive paired BP readings; require at least one pair, record count, and use at least two pairs / alternative reading rules as sensitivity analyses. Confirm comparability with the published CDC reference before interpreting prevalence. Zero readings are not included; flag inconsistent pairs rather than silently repairing them.

Medication: BPQ050A yes/no when observed. A skipped item is interpreted as no only when its documented upstream answer establishes the negative path (BPQ020=no or BPQ020=yes and BPQ040A=no). Refused, unknown, inconsistent and unexplained missing responses remain unknown. For the primary analysis require usable measured BP and determinable medication status; report additional cases identifiable from medication alone separately. Do not confuse measured hypertension prevalence with a clinical diagnosis based on repeated visits.

## 6. Covariates and models

Age, sex as recorded, race/Hispanic origin categories (social/demographic descriptors, not genetic proxies), adult education, family income-to-poverty ratio, BMI, smoking (never/former/current from SMQ020 and SMQ040). Keep missing values distinct from valid categories. Treat age, income and BMI as continuous initially, inspect functional form; report age top-coding. Reference levels: sleep 7–9 hours, male, race/Hispanic-origin code 3, college graduate, never smoker. Collapse education into high school or below (codes 1–3), some college (4), college graduate (5); retain six RIDRETH3 categories. Income ratio is top-coded at 5.

- M0: sleep categories only.
- M1: sleep + age + sex.
- M2 (primary adjusted model): M1 + education + income-to-poverty ratio + race/Hispanic origin.
- M3: M2 + BMI + smoking (extended adjustment; BMI may be an intermediate or confounder).
- M4: nonlinear continuous sleep with natural splines, prespecified 3 degrees of freedom, M2 adjustment, reference 8 hours; exploratory.

Use the M2 complete-case domain for M0–M2; compare M2 and M3 on the M3 complete-case domain separately. Report model-specific available-case results as sensitivity checks. Report missingness and selection differences; complete-case estimates can be biased. No automated significance-driven variable selection. Primary inference: survey-weighted quasibinomial logistic regression in R survey. Python orchestrates and independently checks data preparation and point estimates; ordinary statsmodels estimates are labeled as non-design-based comparisons. Do not label ordinary frequency-weighted regression as complex-survey inference.

Report ORs, 95% CIs, design-based tests, denominators, convergence and model degrees of freedom. Pre-specify t-based coefficient intervals/tests with survey design degrees of freedom (degf of the domain design); also report survey package residual-df inference when positive. A single cycle has limited PSU-level information: report model rank and flag high parameter count relative to design degrees of freedom. M3 and M4 are exploratory and may be non-estimable; do not silently simplify or claim precise inference if unstable. Where feasible, standardized predicted prevalence with valid design-based uncertainty. ORs are prevalence odds ratios, not risk ratios. Secondary and sensitivity tests are exploratory. No requirement for statistical significance.

## 7. Deliverables and validation

- Cohort flow and QC, codebook-derived data dictionary, source manifest.
- Weighted Table 1, missingness, prevalence by sleep category, OR table and forest plot.
- Sensitivity estimates for alternate BP threshold, reading rule, weekend sleep, complete-case domain and extended model.
- Reproducible HTML report and read-only Streamlit display of precomputed results.
- Unit tests for key uniqueness, special codes, skip paths, threshold boundaries and survey-domain preservation; synthetic known-answer fixtures and independent numerical comparison.
- Compare a separate age >=18 benchmark domain (exclude known pregnancies; first three valid paired readings) with NCHS Data Brief 364: crude 48.2%, age-standardized 45.4% (2000 Census standard, ages 18–39, 40–59, 60+). Public pregnancy data are limited to females aged 20–44, so exact replication of the nonpregnant sample is not guaranteed. Distinguish the benchmark from the primary domain and document any methodological differences. Never tune code to match a target without documenting the change.
- Nextflow DSL2 one-command execution, pinned dependencies, Docker and CI. CI on synthetic data is not evidence that the actual survey analysis has run.
- Publish aggregate outputs only, with sparse cells flagged and limitations documented.

## 8. Limitations

Self-reported sleep interval, one examination visit, cross-sectional temporality and reverse causation, residual confounding, possible selection bias from missing data, limited precision in small subgroups, and generalizability restricted to the cycle's target population. No clinical advice or causal interpretation.

## 9. Sources

- [NHANES demographic codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm)
- [Sleep codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SLQ_J.htm)
- [Blood pressure examination codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm)
- [Blood pressure questionnaire codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPQ_J.htm)
- [Body measures codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BMX_J.htm)
- [Smoking codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SMQ_J.htm)
- [NCHS hypertension definition](https://www.cdc.gov/nchs/hus/sources-definitions/hypertension.htm)
- [NHANES weighting](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx)
- [NHANES variance estimation and domain analysis](https://wwwn.cdc.gov/nchs/nhanes/tutorials/VarianceEstimation.aspx)

See [targeted literature review](literature_review.md) and [data dictionary](data_dictionary.md). BPX variable-level frequencies and data schemas require confirmation at ingestion; no participant-level analysis has begun. Protocol choices remain versioned and subject to review before modeling.

## Phase 4 implementation clarification (2026-12-23)

Before fitting models: apply BPX documented editing constraints (even readings, systolic strictly greater than diastolic, systolic <=300 mmHg). Keep the pre-specified positive paired-reading primary definition, and record a separate zero-inclusive sensitivity because CDC explicitly permits diastolic zero. Retain all raw values and counts of excluded pairs. This is a documented operational clarification, not a change selected from association results. See [cohort methods](cohort.md).
