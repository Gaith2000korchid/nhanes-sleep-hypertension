# Data dictionary — NHANES 2017–2018

Reviewed against the CDC codebooks on 2026-12-22. Row counts below are published codebook counts, not measured ingestion results. Source-specific structural missingness is expected; never globally recode 7 or 9 as missing because these are valid sleep durations and ages.

| File | Published rows | Required columns | Codebook |
|---|---:|---|---|
| DEMO_J | 9254 | SEQN, RIDAGEYR, RIAGENDR, RIDRETH3, DMDEDUC2, INDFMPIR, WTMEC2YR, SDMVSTRA, SDMVPSU, RIDSTATR, RIDEXPRG | [CDC](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm) |
| SLQ_J | 6161 | SEQN, SLD012, SLD013 | [CDC](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SLQ_J.htm) |
| BPX_J | 8704 | SEQN, BPXSY1, BPXSY2, BPXSY3, BPXSY4, BPXDI1, BPXDI2, BPXDI3, BPXDI4 | [CDC](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm) |
| BPQ_J | 6161 | SEQN, BPQ020, BPQ040A, BPQ050A | [CDC](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPQ_J.htm) |
| BMX_J | 8704 | SEQN, BMXBMI | [CDC](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BMX_J.htm) |
| SMQ_J | 6724 | SEQN, SMQ020, SMQ040 | [CDC](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SMQ_J.htm) |

## Raw fields and rules

| Variable | Valid values and treatment |
|---|---|
| SEQN | Unique positive integer identifier within each file; retain demographic spine; reject duplicate/null keys and orphan component keys. |
| RIDAGEYR | 0–80; 80 means age 80 or older. Main domain >=20. |
| RIAGENDR | 1 male, 2 female, recorded survey classification. |
| RIDRETH3 | 1 Mexican American, 2 other Hispanic, 3 non-Hispanic White, 4 non-Hispanic Black, 6 non-Hispanic Asian, 7 other/multiracial; categorical, not genetic ancestry. Reference 3. |
| DMDEDUC2 | Adult 20+: 1 below ninth grade, 2 grades 9–11/no diploma, 3 high school/GED, 4 some college/AA, 5 college graduate or higher; 7/9 missing. Collapse 1–3 into high school or below, 4 some college, 5 college graduate (reference). |
| INDFMPIR | 0–5, 5 represents >=5; missing stays missing. |
| WTMEC2YR | MEC weight; finite positive values for design eligibility. |
| SDMVSTRA, SDMVPSU | Masked design strata and PSU; valid nonmissing integer IDs, PSU nested within stratum. |
| RIDSTATR | 1 interviewed only, 2 interviewed and examined; design eligibility requires examined with positive MEC weight. |
| RIDEXPRG | 1 pregnant, 2 not pregnant, 3 unknown; blank not observed. Publicly available only for females 20–44. |
| SLD012, SLD013 | 3–13.5 hours in half-hour increments, 2 means <3, 14 means >=14. Preserve censor flags; exclude censored endpoints from continuous model, retain categories. |
| BPXSY1–4, BPXDI1–4 | mmHg; preserve raw values and missingness. Valid pair requires finite positive systolic/diastolic and systolic > diastolic, systolic <=300 and both readings even; flag inconsistent pairs. Zero excluded from primary analytic means; CDC permits zero diastolic, so retain a zero-inclusive sensitivity. Fourth measurement is an extra attempt. |
| BPQ020 | 1 yes, 2 no (skip medication items), 7 refused, 9 unknown. |
| BPQ040A | 1 advised medication, 2 no (skip BPQ050A), 7/9 unknown. |
| BPQ050A | 1 currently takes medication, 2 no, 7/9 unknown; structurally skipped on documented negative path. |
| BMXBMI | Positive finite kg/m²; published observed range 12.3–86.2; flag unexpected values rather than using observed extrema as universal biological limits. |
| SMQ020 | 1 smoked >=100 cigarettes lifetime; 2 no (skip SMQ040); 7/9 unknown. |
| SMQ040 | 1 daily, 2 some days, 3 not now; 7/9 unknown. |

## Derived fields

- sleep_weekday_category / sleep_weekend_category: short (<7), reference (7–9 inclusive), long (>9), null if unavailable/invalid.
- sleep_weekday_hours / sleep_weekend_hours: uncensored numeric values only; retain raw codes separately.
- bp_n_pairs, mean_sbp, mean_dbp: count/means of valid paired readings, all four in primary; first three in benchmark sensitivity.
- antihypertensive: yes/no/unknown; consistent observed BPQ050A or documented negative upstream path with skipped downstream responses. Unexpected downstream responses on skip paths are QC flags and unknown.
- hypertension_130_80 / hypertension_140_90: binary if BP means and medication status known, otherwise null; separate medication-only positive flag.
- smoking: never (<100 lifetime), former (>=100 and SMQ040=3), current (>=100 and SMQ040=1/2), unknown otherwise. Inconsistent skip patterns flagged.
- design_eligible, adult_domain, outcome_domain, primary_complete_case, extended_complete_case, benchmark_domain: explicit boolean flags. Preserve all eligible design records when constructing survey design.
- Exclusion reason and join-match flags: reproducible cohort accounting; raw and derived participant-level files remain untracked.

Reference categories: sleep 7–9, male, race/Hispanic origin code 3, college graduate, never smoker. Exact coding will be tested against synthetic cases and actual schemas before fitting models.
