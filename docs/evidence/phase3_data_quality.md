# NHANES 2017–2018 — Phase 3 data quality

Scope: raw source coverage and one-to-one joins. No clinical derivations,
exclusions, imputation, weights or statistical estimates are applied here.

- Demographic records preserved: 9,254/9,254
- Merged columns: 32
- Unique SEQN: 9,254; duplicates: 0
- Present in all six sources: 5,828
- At least one component absent: 3,426

## Source coverage

| Source | Rows | Matched | Absent | Coverage | Orphans | Duplicates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DEMO_J | 9,254 | 9,254 | 0 | 100.00% | 0 | 0 |
| SLQ_J | 6,161 | 6,161 | 3,093 | 66.58% | 0 | 0 |
| BPX_J | 8,704 | 8,704 | 550 | 94.06% | 0 | 0 |
| BPQ_J | 6,161 | 6,161 | 3,093 | 66.58% | 0 | 0 |
| BMX_J | 8,704 | 8,704 | 550 | 94.06% | 0 | 0 |
| SMQ_J | 6,724 | 6,724 | 2,530 | 72.66% | 0 | 0 |

## Raw missingness

Blank SAS values only. Special response codes remain unchanged. Source absence
and blank values within present records are counted separately.

| Variable | Source | Source absent | Missing in source | Nonmissing in source | Total missing | Missing among present |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| RIDAGEYR | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| RIAGENDR | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| RIDRETH3 | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| DMDEDUC2 | DEMO_J | 0 | 3,685 | 5,569 | 3,685 | 39.82% |
| INDFMPIR | DEMO_J | 0 | 1,231 | 8,023 | 1,231 | 13.30% |
| WTMEC2YR | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| SDMVSTRA | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| SDMVPSU | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| RIDSTATR | DEMO_J | 0 | 0 | 9,254 | 0 | 0.00% |
| RIDEXPRG | DEMO_J | 0 | 8,144 | 1,110 | 8,144 | 88.01% |
| SLD012 | SLQ_J | 3,093 | 48 | 6,113 | 3,141 | 0.78% |
| SLD013 | SLQ_J | 3,093 | 57 | 6,104 | 3,150 | 0.93% |
| BPXSY1 | BPX_J | 550 | 2,402 | 6,302 | 2,952 | 27.60% |
| BPXSY2 | BPX_J | 550 | 2,141 | 6,563 | 2,691 | 24.60% |
| BPXSY3 | BPX_J | 550 | 2,166 | 6,538 | 2,716 | 24.89% |
| BPXSY4 | BPX_J | 550 | 8,148 | 556 | 8,698 | 93.61% |
| BPXDI1 | BPX_J | 550 | 2,402 | 6,302 | 2,952 | 27.60% |
| BPXDI2 | BPX_J | 550 | 2,141 | 6,563 | 2,691 | 24.60% |
| BPXDI3 | BPX_J | 550 | 2,166 | 6,538 | 2,716 | 24.89% |
| BPXDI4 | BPX_J | 550 | 8,148 | 556 | 8,698 | 93.61% |
| BPQ020 | BPQ_J | 3,093 | 0 | 6,161 | 3,093 | 0.00% |
| BPQ040A | BPQ_J | 3,093 | 4,024 | 2,137 | 7,117 | 65.31% |
| BPQ050A | BPQ_J | 3,093 | 4,219 | 1,942 | 7,312 | 68.48% |
| BMXBMI | BMX_J | 550 | 699 | 8,005 | 1,249 | 8.03% |
| SMQ020 | SMQ_J | 2,530 | 868 | 5,856 | 3,398 | 12.91% |
| SMQ040 | SMQ_J | 2,530 | 4,365 | 2,359 | 6,895 | 64.92% |

## XPT zero decoding corrections

Exact 2^-260 decoder artifacts restored to zero; not clinical recoding.

- DEMO_J: RIDAGEYR=357; INDFMPIR=91; WTMEC2YR=550
- SLQ_J: none
- BPX_J: BPXDI1=134; BPXDI2=124; BPXDI3=127; BPXDI4=9
- BPQ_J: none
- BMX_J: none
- SMQ_J: none

## Raw design diagnostics

- age_20_or_more_raw: 5,569
- age_missing: 0
- age_outside_documented_range: 0
- sex_missing_or_unexpected: 0
- interview_only_raw: 550
- examined_raw: 8,704
- exam_status_missing_or_unexpected: 0
- mec_weight_missing: 0
- mec_weight_zero_or_negative: 550
- mec_weight_zero: 550
- mec_weight_negative: 0
- interview_only_nonzero_or_missing_weight: 0
- examined_nonpositive_or_missing_weight: 0
- strata_count: 15
- nested_stratum_psu_count: 30
- stratum_missing: 0
- psu_missing: 0
- examined_positive_weight_nonmissing_design_ids: 8,704
- BPX_J: present_not_examined=0; examined_not_present=0
- BMX_J: present_not_examined=0; examined_not_present=0

## Reproducibility

- Reader: pandas 2.2.3
- Merged CSV SHA-256: `a1e32d9e668d8d53fd799f3c0c64481868c6741280b3287f299bdac131eddfba`
- Merged CSV size: 1,239,964 bytes
- Exact CSV round-trip validated. The participant-level CSV is not published.
- Source hashes are listed in the companion JSON; retrieval timestamps are omitted.
- Coverage is not the final analytic sample. Skip logic and survey domains follow
  in Phase 4. Small raw counts are not inferential statistics.
