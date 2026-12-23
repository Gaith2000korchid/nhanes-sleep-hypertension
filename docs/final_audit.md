# Phase 13 — final portfolio audit

Date: 23 December 2026. Audited baseline: [8d21a29](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/commit/8d21a29f162c00f3b4d2e25c9e8c4e042e54e881). Verdict: **FINALIZED_PORTFOLIO_WITH_RESERVES**. This audit reviews implementation, actual execution evidence and reporting; it is not external scientific peer review or a full security assessment.

## Acceptance matrix

| Criterion | Verdict and evidence |
| --- | --- |
| Protocol and scope | Version 0.2 dated before modeling; reviewed draft/provisional, not registered. Cross-sectional association, not prediction or causal inference. |
| Source lineage | Six official XPTs, reference hashes/schema, one-to-one demographic merge; 9,254 records, no lost demographic rows. |
| Derivations | Codebook/skip-rule gates; 8,704 design-eligible, 5,265 adults, 4,315 primary and 4,262 extended complete cases. |
| Survey analysis | R survey design constructed before domain restriction, MEC weights, nested PSUs, 15 design df. |
| Independent checks | 91 descriptive estimates/SEs, 64 model coefficients, 824 covariance entries, 43 spline contrasts, 32 sensitivity contrasts; numerical tests passed. |
| Scientific interpretation | Primary M2 results consistent across coefficient, sensitivity, report and dashboard evidence. No statistically significant primary association; not equivalence. |
| Scientific reporting | Frozen Phase 9 report and Phase 10 dashboard; snapshot integrity verified. No independent visual browser review. |
| Engineering | Locked Python runtime and R archive closure; Docker base digests; Nextflow online, resume, fresh network-disabled offline run and two negative runs. |
| CI | #51 and #52 both 8/8 jobs successful; 169 tests per interpreter, Ruff, coverage and actual-data replay. |
| Local verification | Owner-provided WSL logs demonstrate successful Phase 11 online run and resume (64 s, 39 hashes unchanged); not independently retrieved or a local Phase 12 offline replay. |
| Integrity | All 52 pre-Phase-13 evidence blobs preserved; no raw work/data/results files tracked. |
| Security | Technical controls pass; one unresolved optional Pillow advisory; no system/R advisory audit or comprehensive secret/history scan. |
| Attribution | Baseline main history: 60 commits, all author and committer logins Gaith2000korchid; no co-author trailers or merge commits. Connector contributors endpoint unavailable; no claim about UI cache or independent human authorship. |
| License and release | No software license chosen, no release tag/registry deployment added, visibility unchanged. |

## Scientific review

The primary M2 conditional prevalence odds ratio for short sleep is 0.997 (0.831–1.195; p=0.9706); long sleep 1.153 (0.804–1.654; p=0.4128), global p=0.6808. Both design-df and residual-df inference support the non-significant primary result. M2 rank 13 with residual df=3 limits precision; M3 rank 16, covariance rank 15 and residual df=0 prevents conventional residual-df inference. M4 residual df=2. The exact-limit covariance discrepancy was separately assessed, not confused with reproducing R's stored working-weight convention.

Weighted complete-case prevalence is 48.94% (46.12–51.77), not the crude fraction of cases, nor a definitive estimate for every US adult. The age-18+ benchmark is approximate: crude 48.26% versus 48.2%, age-standardized 45.55% versus 45.4%, with 5,169 versus 5,199 in the reference sample. Differences in eligibility, available pregnancy information and BP rules matter. Same-cycle agreement is not external replication.

The 16 exploratory sensitivity variants include alternate BP threshold/reading rules, weekend sleep, complete-case/available-case comparison and extended adjustment. Long weekend sleep is nominally significant under design df (p=0.0482) but not residual df (p=0.1206); no multiplicity correction or formal weekday/weekend interaction test. The nonlinear Wald test p=0.4411 addresses nonlinear terms only. Model-based standardized prevalence is conditional on the weighted complete-case covariate distribution, not an intervention effect.

Rechecked official [CDC codebook](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/SLQ_J.htm), [survey variance guidance](https://wwwn.cdc.gov/nchs/nhanes/tutorials/VarianceEstimation.aspx), [weighting](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx) and [NCHS report 364](https://www.cdc.gov/nchs/products/databriefs/db364.htm) on the audit date. Sleep is the main reported sleep period, rounded and censored, not total 24-hour objectively measured sleep. The literature review is targeted, not systematic.

Remaining scientific limitations: cross-sectional temporality/reverse causation, measurement error, residual confounding (including sleep disorders and other unmodeled covariates), limited survey degrees of freedom and sparse domains, selection from complete-case analysis (617 otherwise eligible sleep/outcome observations excluded for M2 covariates), no imputation/MNAR analysis or independent replication. No clinical prediction, external validation or clinical decision support.

## Technical and documentary review

CI #52 reproduced the phase 12 offline, negative, container-control, coverage and repository/security evidence blobs exactly. Its online verification JSON is separately preserved under phase13; the report hash can change across fresh runs due to source retrieval metadata and runtime details. Prior evidence is immutable. The existing Phase 9 report contains a historical R-lock statement that was accurate at that phase; current README and workflow docs supersede it without altering the frozen report.

Coverage is 90.68% combined Python execution (1,793/1,919 statements, 473/580 branches); 66.87% test-only. It excludes R, shell, Nextflow/Groovy and packaging scripts. Separate known-answer R checks and real-data execution remain essential. Cache_guard has the lowest measured combined package coverage (74.07%). The complete workflow is locally reproducible as demonstrated by owner logs, and the isolated offline mode is tested in CI. CI runtime is Linux/amd64; no ARM/macOS-native qualification or large-scale throughput benchmark.

The code executes as a local research workflow; no deployed API, database, cloud warehouse, machine-learning training, clinical integration or production SLA. Jupyter was originally planned but not implemented. No software license was selected; choose one explicitly before claiming open-source reuse. No registry image or formal release tag was created. No other repository or visibility setting changed.

## Security reserve and next review

The optional dashboard remains loopback-only by default. The recorded Python advisory scan reduced 46 findings to one unresolved Pillow 13.0.0 advisory with no listed fix; the six locked scientific runtime packages had zero findings at scan time. The policy rejects new findings or a listed fix, and does not claim that the existing risk is resolved. No untrusted uploads or public deployment. The format-based secret scan excludes entropy detection and history; the audit does not establish absence of secrets or vulnerabilities. Review OS/R vulnerabilities and the remaining optional advisory before any broader distribution or deployment.

## Evidence and attribution

- [CI #51](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51363035717) and [CI #52](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51364076658)
- [Final audit record and historical Git blob inventory](evidence/phase13/audit.json)
- [CI #52 online verification](evidence/phase13/ci52_online.json)
- [Phase 12 evidence and limitations](phase12.md)
- [Local WSL evidence](evidence/phase11/local_wsl.json)

The repository is a personal, AI-assisted portfolio project. Git author/committer metadata identifies the account responsible for commits, not the extent of unaided human coding. Scientific understanding and owner review remain necessary. The final README is written for a technical/scientific reader, not to suggest employment, peer-reviewed publication or clinical qualification.
