# Phase 4 — clinical derivation and cohort domains

Run after phase 3: `uv run --locked nhanes-sleep cohort`.

Input is the exact validated Phase 3 CSV (SHA-256 and ordered schema checked against the tracked evidence). Output is the full 9,254-row spine, not a filtered analytic sample. Participant-level data stay in ignored data/processed/cohort.csv. The aggregate JSON and Markdown include the sequential cohort flow and Mermaid diagram, domain counts, source-path diagnostics and provenance.

## Clinical rules

- Weekday and weekend categories use <7, 7–9 inclusive, >9 hours. Codes 2 and 14 retain category membership but continuous hours are missing. Only half-hour values 3–13.5 are exact. Sleep is the usual reported main sleep interval, not objectively measured total daily sleep.
- BP uses valid paired readings, all four possible attempts for the primary rule, first three for the benchmark. CDC editing rules require even measurements, systolic > diastolic and systolic <=300. Protocol v0.2 excludes zero diastolic readings in the primary mean; the CDC permits zero, so a separate zero-inclusive sensitivity domain and outcome are retained. The source decoding correction from phase 3 is not undone.
- BPQ020=no with both downstream items blank, or BPQ020=yes/BPQ040A=no with BPQ050A blank, establishes no medication. A reached BPQ050A yes/no establishes current treatment. Refused/unknown/unexplained blank or contradictory skip path stays unknown. SMQ020=no with skipped SMQ040 gives never (<100 cigarettes), otherwise valid reached SMQ040 defines former/current.
- Both usable measured BP and determinable medication are required for primary hypertension, at 130/80 or current medication. 140/90, first three readings and zero-inclusive definitions retained. Medication-only positives without usable BP flagged, not included by default.
- Raw codes retained; age 80 is topcoded, income 5 is topcoded, education grouped, pregnancy unknown/not observed is distinct from documented not pregnant.

## Survey domains and flow

All 8,704 eligible examined design records are retained with original MEC weights and masked IDs. Eligibility requires examined status, finite positive weight and nonmissing positive integral strata/PSU. No weight rescaling or population inference is performed. Domain flags must be applied to a design built on all eligible records, not by dropping out-of-domain records before design creation. Domain-specific strata/PSU counts are diagnostics, not a substitute for R survey variance inference.

Sequential exclusion precedence: design, age >=20, valid BP, known medication, valid weekday sleep, M2 covariates. M0/M1 available-case flags are retained; M0–M2 primary nested comparison uses primary_complete_case; M2/M3 comparison uses extended_complete_case. Continuous, weekend, at least two pairs, known-pregnancy exclusion, zero-inclusive and 18+ first-three benchmark domains are available. The benchmark excludes known pregnancy only; public status is limited to females 20–44 and exact replication of NCHS is not guaranteed.

Independent frequency checks use full-source published codebook counts for medication, smoking, censored sleep and pregnancy, rather than tuning cohort size to any target. See [BPQ](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPQ_J.htm), [SMQ](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SMQ_J.htm), [SLQ](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SLQ_J.htm), [BPX](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/BPX_J.htm), and [DEMO](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DEMO_J.htm). No prevalence, OR or causal conclusions in this phase.

## Verified execution

[CI run 16](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51193674254) completed all tests and real-data replay. The exact [cohort flow and report](evidence/phase4_cohort.md) and [JSON report](evidence/phase4_cohort.json) are versioned. Primary complete-case N=4315, extended N=4262. The 9254-row participant-level CSV remains ignored and is not published. All reported domain counts are unweighted.
