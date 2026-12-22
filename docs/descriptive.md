# Phase 5 — weighted descriptive statistics

Use R 4.5.2 and survey 4.5 (CI checks the survey version; transitive R dependencies are recorded in sessionInfo, not fully locked yet). Python dependencies remain unchanged. After cohort construction:

```bash
Rscript analysis/survey_descriptive.R --self-test
uv run --locked nhanes-sleep describe
```

All 8,704 design-eligible records enter svydesign with WTMEC2YR, SDMVSTRA and SDMVPSU nested within strata, without weight rescaling or FPC. Domains are selected from this design, never constructed anew from complete cases. Use Taylor linearization; t critical values with domain design degrees of freedom; logit-delta 95% intervals for proportions, t intervals for means. Flag and suppress boundary/zero-variance estimates, unweighted n<30, effective n<30 (min(n,p(1-p)/SE²)), or fewer than ten events/non-events. These are conservative project screening rules, not a complete implementation of the NCHS Korn–Graubard publication standard. Standardized benchmark uses logit-delta intervals and joint Taylor covariance; not a formal NCHS reliability certification.

Table 1: common M2 domain overall and by sleep; unweighted available denominators, missing count, weighted means or proportions, 95% intervals. BMI/smoking are available-case within M2. Prevalence is descriptive and unadjusted, including M2, M3 and available adult-outcome domains. No causal conclusions or p-values for between-group comparisons.

Benchmark: approximate Phase 4 domain N=5,169, age >=18, known pregnancies excluded, first three positive valid BP pairs, determinable medication. NCHS Data Brief 364 reports N=5,199, crude 48.2%, age-standardized 45.4%. Differences in eligibility and handling zero DBP mean exact replication is not expected. Standard population counts (thousands) 85,671 / 72,816 / 45,364 for ages 18–39 / 40–59 / 60+ are sums of Table 1 in [Klein & Schoenborn, 2001](https://www.cdc.gov/nchs/data/statnt/statnt20.pdf), normalized over ages 18+. Use joint influence-function covariance, not independent age-stratum variances. See [CDC benchmark](https://www.cdc.gov/nchs/products/databriefs/db364.htm) and [survey variance tutorial](https://wwwn.cdc.gov/nchs/nhanes/tutorials/VarianceEstimation.aspx).

Python verifies each available-case denominator and unsuppressed estimate and standard error independently using weighted ratios and full-design PSU totals, including zero contributions outside domains. Absolute tolerance 1e-8. Produces aggregate report and two deterministic SVG figures. No participant-level files published. R session records versions. CI compares reruns. This phase is descriptive only.

## Verified execution

[CI run 19](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51197555398) completed successfully. See [Table 1 and prevalence report](evidence/phase5/report.md), [aggregate CSV](evidence/phase5/estimates.csv), [Python checks](evidence/phase5/verification.json), [R session](evidence/phase5/r_session.txt), and the [sleep prevalence](evidence/phase5/prevalence.svg) and [benchmark](evidence/phase5/benchmark.svg) figures. All 91 estimates and standard errors matched the independent calculation within 1e-8. Both runs generated identical core outputs. No participant-level data uploaded or committed.
