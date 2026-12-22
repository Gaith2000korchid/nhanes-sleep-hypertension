# Phase 4 — NHANES cohort construction

Unweighted counts; no prevalence or association estimates. Full demographic spine retained.

## Sequential primary cohort flow

```mermaid
flowchart TD
  n0["Demographic spine: 9,254"]
  n0 --> n1["Remaining: 8,704"]
  n0 --> x1["Excluded: 550 — not design eligible"]
  n1 --> n2["Remaining: 5,265"]
  n1 --> x2["Excluded: 3,439 — age below 20 or unknown"]
  n2 --> n3["Remaining: 4,986"]
  n2 --> x3["Excluded: 279 — no valid positive bp pair"]
  n3 --> n4["Remaining: 4,973"]
  n3 --> x4["Excluded: 13 — unknown medication"]
  n4 --> n5["Remaining: 4,932"]
  n4 --> x5["Excluded: 41 — missing weekday sleep"]
  n5 --> n6["Remaining: 4,315"]
  n5 --> x6["Excluded: 617 — missing m2 covariates"]
```

| Step | Excluded | Remaining |
| --- | ---: | ---: |
| demographic_spine | 0 | 9,254 |
| not_design_eligible | 550 | 8,704 |
| age_below_20_or_unknown | 3,439 | 5,265 |
| no_valid_positive_bp_pair | 279 | 4,986 |
| unknown_medication | 13 | 4,973 |
| missing_weekday_sleep | 41 | 4,932 |
| missing_m2_covariates | 617 | 4,315 |

## Domains

| Domain | N | Strata present | Nested PSUs | Singleton strata |
| --- | ---: | ---: | ---: | ---: |
| design_eligible | 8,704 | 15 | 30 | 0 |
| adult_domain | 5,265 | 15 | 30 | 0 |
| outcome_domain | 4,973 | 15 | 30 | 0 |
| m0_available | 4,932 | 15 | 30 | 0 |
| m1_available | 4,932 | 15 | 30 | 0 |
| primary_complete_case | 4,315 | 15 | 30 | 0 |
| extended_complete_case | 4,262 | 15 | 30 | 0 |
| continuous_domain | 4,285 | 15 | 30 | 0 |
| weekend_complete_case | 4,311 | 15 | 30 | 0 |
| two_pair_domain | 4,273 | 15 | 30 | 0 |
| exclude_pregnancy_domain | 4,273 | 15 | 30 | 0 |
| zero_inclusive_domain | 4,324 | 15 | 30 | 0 |
| benchmark_domain | 5,169 | 15 | 30 | 0 |

## All record diagnostics

- medication_status: negative_skip_no_advice=192; negative_skip_no_diagnosis=4014; observed_no=292; observed_yes=1650; source_absent=3093; unknown_response=13
- smoking_status: negative_skip=3497; observed=2359; outside_target=868; source_absent=2530
- weekday_sleep_status: blank=48; exact=6073; left_censored=27; right_censored=13; source_absent=3093
- weekend_sleep_status: blank=57; exact=6061; left_censored=12; right_censored=31; source_absent=3093
- pregnancy_status: indeterminate=89; not_observed=8144; not_pregnant=966; pregnant=55

## Adult domain diagnostics

- bp_pair_counts: 0=279; 1=45; 2=98; 3=4843
- partial_bp_pairs: 0
- invalid_nonzero_bp_pairs: 0
- zero_diastolic_pairs: 87
- medication_only_positive_without_bp: 80
- missing_m2: age=0; sex=0; race=0; education=12; income_ratio=697
- missing_m3: bmi=90; smoking=0
- age_topcoded: 382
- weekday_sleep_categories: long=597; reference=3283; short=1341; unknown=44

## Primary sleep categories

- long: 471
- reference: 2743
- short: 1101

## Provenance and limitations

- Input SHA-256: a1e32d9e668d8d53fd799f3c0c64481868c6741280b3287f299bdac131eddfba
- Output SHA-256: e4c8b6cb1ce62fef44b578f506eadb4cda8031069730c7b1794d4bb538d314d4
- Retained rows: 9,254
- Participant-level outputs are not published.

- Counts are unweighted; domain membership is not clinical prevalence.
- All positive-weight examined design records are retained, even outside domains.
- Observed domain PSU counts are diagnostics, not final survey variance degrees of freedom.
- M0–M2 share primary_complete_case; M2/M3 extended comparison uses extended_complete_case.
- Public pregnancy status is limited; benchmark is an approximation.
