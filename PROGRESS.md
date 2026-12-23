# Progress log

## 2026-12-22 — Phase 0 started

- Public repository initialized on main.
- README: commit 7496646883712805c17cfdd8e81f72095d5e3f59.
- Draft statistical analysis plan: commit c12410b8348fc4f284212d2f361cee55b39798ea.
- Both commits verified via GitHub metadata: author and committer Gaith2000korchid.
- Proposed single-cycle 2017–2018 analysis, adults aged 20+, weekday sleep categories, hypertension definition 130/80 or current medication, complex survey design with MEC weights, strata and PSUs.
- R survey proposed as primary inference engine; Python for workflow, processing and independent checks.
- CDC sleep, demographics, BP, medication and survey-method documentation consulted. Detailed variable mapping, literature review and protocol approval remain pending.
- No participant data downloaded, no analytical code implemented, no tests executed, no models fitted, no scientific results.
- Status: Phase 0 IN_PROGRESS. Phases 1–13 NOT_STARTED.

## 2026-12-22 — Phase 0 review

- Targeted literature review: 3db72fd631bd2359a1f07b54a0df27dd073be431.
- Codebook-derived data dictionary: adca0f82105e12f56b88e4be2e88ed6a883ccd9f.
- Protocol v0.2: af27abf2a468e11fb8abfcc47bbb91a656606074. Clarified benchmark domain, reference categories, nested-model domains and survey degrees of freedom.
- Official external benchmark: 48.2% crude and 45.4% age-standardized hypertension prevalence among adults 18+ in NCHS Data Brief 364; not our results. Exact replication may be limited by publicly available pregnancy status and reading rules.
- All seven preceding commits verified as authored and committed by Gaith2000korchid. Contributors UI not directly checked.
- Phase 0: REVIEW_READY, not independently validated. BPX detailed frequencies and actual schemas still require ingestion verification. No code, data downloads, model fits or tests yet. Phases 1–13 NOT_STARTED.

## 2026-12-22 — Phase 1 implementation

- Owner approved the provisional phase 0 framing. Status: VALIDATED_PROVISIONAL; codebook/schema and independent scientific checks remain pending.
- Added installable src-layout Python package, version 0.1.0, strict protocol v0.2 YAML configuration, CLI, pytest tests, data ignore rules, and GitHub Actions matrix (3.12/3.13). Primary development target 3.12.
- Local environment Python 3.13.5, PyYAML 6.0.3, pytest 9.0.2, setuptools 82.0.1. 18 tests passed; editable installation without dependency resolution and CLI smoke checks passed. Git ignore checks passed for four representative paths.
- Local network DNS unavailable; uv lock --offline failed because required registry metadata is not cached. Ruff and Python 3.12 unavailable locally. CI configured to resolve or verify lock, lint, test and upload lock artifact. CI result and lockfile commitment pending; not a fully locked environment yet.
- Phase 1: IMPLEMENTED_LOCAL_TESTS_PASSED, pending CI and lock. Phases 2–13 NOT_STARTED. No participant records or scientific results.

## 2026-12-22 — Phase 1 acceptance

- Implementation commit: ee389ed3eb60e6a970b8317f4e2130a7f6ffd556. All nine new file blob hashes match the locally tested/prepared files.
- GitHub CI [run 1](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51164436284) succeeded; retrieved uv-lock artifact 17592670838. ZIP SHA-256 cfd524401fd9d7dca3f5bbb055b1441e3098a3032459254c2a5a51b1024b2dc3 matches GitHub metadata. Extracted uv.lock SHA-256 960fe4d3241eb88aec95b4362361a616d4c531ed4e7ff096125f53212c99e103; Git blob d6dd004b52438169da5b217d5b7bc7095db04cdc. Committed unchanged in 5da780aaa8ab4a4c938ee42e81d6d6269b598f56. CI run 2 succeeded.
- Initial matrix logs revealed that uv run could select the pinned default interpreter rather than the matrix interpreter. Corrected with explicit --python for every command, runtime version assertion, and mandatory uv lock --check in 18d3b49822e5f630d1e0ca0d730e0f45082b97a4.
- [CI run 3](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51165886754): both 3.12 and 3.13 jobs completed successfully, including runtime version assertion, locked install, Ruff, pytest, CLI and ignore checks. 18 tests per interpreter. README quickstart updated in b6a938049cb1655e5a77ed8123f36cc7a0d2dd5d.
- All preceding commits checked individually: author and committer Gaith2000korchid. Contributors UI not directly checked. No other repository changed.
- Phase 1: VALIDATED (software initialization only). Phase 0: VALIDATED_PROVISIONAL. Phases 2–13 NOT_STARTED. Data acquisition, scientific inference, R/Nextflow/Docker, and real results are not yet implemented. Ignore rules reduce accidental tracking; they are not an absolute security barrier. No participant-level data downloaded or committed.

## 2026-12-22 — Phase 2 implementation

- Phase 1 baseline HEAD: 33a29d0436aaf20878ade9825ec7dbad5655db68. Added fixed official source catalogue, pandas XPT reader, bounded HTTPS downloads, verified cache, offline replay, reference-manifest comparison, atomic aggregate metadata output, CLI and synthetic tests.
- CDC codebooks confirm BPX_J expected rows = 8704. Other reference totals retained. Source and analytic results remain distinct.
- Added pandas 2.2.3 as a direct dependency. CI temporarily resolves the lock and prints its exact contents and Git blob hash for transfer without a bot commit. The bootstrap step will be removed once the generated lock is published and checked.
- Phase 2: IMPLEMENTED, awaiting test and real-data execution. Phase 3+ NOT_STARTED. No new analytical findings.

## 2026-12-22 — Phase 2 initial real-data evidence

- Implementation commit c7b98586a9c7e3a123c0bd2aa90c3a4f30f07d7e; [CI run 6](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51177499874). Both Python matrix jobs succeeded with 33 tests and Ruff; Python 3.12 log verified. The real-ingestion job downloaded all six official CDC files (6 download, 0 cache); replayed offline (0 download, 6 cache); byte-for-byte manifest comparison succeeded. Total 9,665,440 bytes and 45,708 cumulative rows; counts match published codebook totals. No unique analytic cohort count or clinical result claimed.
- Locked pandas 2.2.3 dependency set generated by CI, recovered unchanged from logs and verified by Git blob hash c14b4999ece216af46cc1323e8415cefbffb1c19. Committed in 6021ff2c43ed118ac88211ba2670714c499ef0ca.
- Reference source manifest recovered unchanged from real job logs and verified by Git blob hash 33e6e5accca7d75568a9ad28441339dad94f247b; committed in 16ad98675e2009ae69954bc604a38c2ff2ba661b. Only aggregate provenance/metadata are committed; no raw records are uploaded or tracked.
- Restored mandatory lock check, pinned source-reference comparison on fresh download and offline replay, added HTTP failure/retry/boundary tests and malformed cached URL checks. Awaiting validation of this final configuration.
- All three phase 2 commits before this entry verified as authored and committed by Gaith2000korchid. Local direct CDC DNS failed; real acquisition on GitHub-hosted Linux only.

## 2026-12-22 — Phase 2 acceptance

- Final implementation commit: e4824310a3249f2843b14488e1ae3ae1a86570e1. [CI run 9](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51178255231) completed successfully.
- Python 3.12.16: 46 tests passed in 1.67s; Python 3.13.18: 46 tests passed in 1.42s. Both Ruff checks, locked installs, runtime-version assertions, CLI and ignore checks succeeded.
- A second independent fresh acquisition on the GitHub-hosted runner at 21:47 UTC downloaded six files directly from CDC and matched all six committed SHA-256 digests, byte counts, row counts and ordered column names. Offline replay reused all six cached files without downloads and produced a byte-identical manifest within that run. Second-run manifest Git blob 94d81a6a448e78ec75dc6da934f35aeb22af9dcd (retrieval timestamps differ from the first run, as expected).
- Observed file dimensions: DEMO_J 9254×46 (3412720 bytes), SLQ_J 6161×11 (470560), BPX_J 8704×21 (1466000), BPQ_J 6161×11 (544560), BMX_J 8704×21 (1466000), SMQ_J 6724×37 (2305600). Total 9665440 bytes and 45708 file rows; not distinct respondents. No clinical estimates.
- Four preceding phase 2 commits individually verified with author and committer Gaith2000korchid; no co-author trailers. Contributors UI not directly checked. No other repository changed. Only provenance and schemas are published, not raw or participant-level data.
- Phase 2: VALIDATED. Phase 1: VALIDATED. Phase 0: VALIDATED_PROVISIONAL. Phases 3–13 NOT_STARTED. Phase 3 will verify SEQN uniqueness, cross-file coverage, missingness and join cardinality; clinical derivations remain Phase 4. Local direct CDC network was unavailable; actual acquisition and automated tests ran on GitHub Actions. Reference hashes are project-observed, not CDC-signed checksums; concurrent cache writers unsupported.

## 2026-12-22 — Phase 3 implementation

- Phase 2 baseline HEAD 72d52e24e73a1d4aee3ea4f083b2e81084195899; CI run 10 succeeded. Added offline snapshot verification, strict SEQN and schema validation, protocol-column projection, one-to-one left joins and presence flags. Preserves raw codes, demographic spine and every selected source value. Reports source coverage, absent vs within-source blank fields, and raw exam/design diagnostics. No analytic filtering or clinical derivation.
- Added deterministic ignored CSV output with exact pandas numeric/Boolean round-trip and aggregate JSON/Markdown evidence. No new dependencies; phase 2 uv.lock and source manifest unchanged. CI runs fresh ingestion, two real QC merges, byte/hash comparisons, and uploads only aggregate reports. Synthetic known-answer and failure tests added.
- Phase 3: IMPLEMENTED, awaiting CI and real QC evidence. Phases 4–13 NOT_STARTED.

- CI run 11 passed 71 tests on both interpreters and produced a deterministic six-source merge, but independent codebook comparison detected a zero-weight discrepancy: 0 nonpositive weights instead of 550 documented zero MEC weights. Initial report is not accepted. Added exact XPT zero decoder correction (pandas issue #30051), audit counts, CDC codebook gates and regression tests; raw source bytes remain unchanged. Awaiting corrected real execution.

## 2026-12-22 — Phase 3 acceptance

- Implementation e2293a70d0a52ce65b88b03f0e88393d6808cac1; CI run 11 passed 71 tests and real merge, but independent CDC comparison invalidated the initial zero-weight diagnostic. Corrective commit f09a694e818ff2b9a75f119e7effdf9d71e44de4 restored the exact XPT decoding artifact, added codebook checks and regression tests. Run 12 failed Ruff import spacing; fix 3a23dd978cf5e8cae01678add7f2b1148d4e2aa2. No weakening of checks.
- Final code [CI run 13](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51191822935) completed SUCCESS. Python 3.12.16: 73 tests in 2.03s; Python 3.13.18: 73 tests in 3.34s. Ruff and uv lock verification passed on both. Fresh six-file official acquisition matched the frozen source manifest; offline ingestion replay passed. Two real quality runs produced identical JSON and Markdown, identical CSV SHA-256, and exact numeric/Boolean CSV round-trip. No tracked data/results files.
- Real merge: 9254×32, 9254 unique SEQN, zero duplicate/invalid/orphan source keys and zero lost demographics. 27 selected raw variables including SEQN; five component flags. Source presence: DEMO 9254, SLQ 6161, BPX 8704, BPQ 6161, BMX 8704, SMQ 6724. All six present 5828, at least one component absent 3426. These are source coverage counts, not clinical or analytic eligibility. 5569 raw age >=20, 8704 examined, 550 interview only. 550 zero MEC weights; zero negative weights, zero exam/weight mismatches; 15 strata and 30 nested strata/PSUs. BPX/BMX membership agrees exactly with examination status.
- Exact decoder correction counts: DEMO_J RIDAGEYR 357, INDFMPIR 91, WTMEC2YR 550; BPX_J BPXDI1 134, BPXDI2 124, BPXDI3 127, BPXDI4 9; total 1392 cells. No other source/field corrections. This restores the documented XPT zero artifact, not imputation or clinical recoding. Missingness is raw SAS blanks, separately measured among present source rows and absent source rows; special codes remain untouched.
- Final ignored CSV: 1239964 bytes, SHA-256 a1e32d9e668d8d53fd799f3c0c64481868c6741280b3287f299bdac131eddfba. Aggregate reports recovered verbatim from CI logs; Git blob hashes verified: JSON b8f0447ba3b455ac4028fa28bdec1c0c21470b1f; Markdown 43c3abd7c9848285583895819e752d4e1a82236a. Published under docs/evidence/phase3_data_quality.*. Original Phase 2 manifest and uv.lock unchanged. No raw XPT/CSV uploaded or tracked.
- All three phase 3 code commits individually checked as authored and committed by Gaith2000korchid. No co-author trailers. Contributors UI not directly inspected. No other repository changed.
- Phase 3: VALIDATED. Phase 2 and 1: VALIDATED. Phase 0: VALIDATED_PROVISIONAL. Phases 4–13 NOT_STARTED. Real processing was executed on GitHub Actions, not on the local PC. Phase 4 must implement clinical derivation, skip logic, survey domain and cohort flow. No hypertension prevalence, sleep association or model result exists yet. The multi-output publication is not a single transaction; concurrent cache/output writers unsupported.

## 2026-12-23 — Phase 4 implementation

- Baseline HEAD 14546ad704eeeb37ac85903edfefa278d32e491b. Reviewed CDC BPQ, SMQ, SLQ, BPX and DEMO codebooks. Clarified CDC BP editing requirements (even measurements, SBP > DBP, SBP <=300); kept protocol positive-pair rule and added zero-inclusive sensitivity because CDC permits DBP zero. No model fitting or outcome-driven choice.
- Added verified Phase 3 input, clinical derivations, skip-path status, explicit survey and complete-case domains, exclusion precedence, aggregate flow/report and independent published-frequency checks. CI repeats real derivation and compares outputs; no new dependencies. Phase 4 IMPLEMENTED, awaiting CI.

## 2026-12-23 — Phase 4 acceptance

- Implementation 9a29ae0af0ea20fc2ca2f766ffeb592094c2e140; run 15 failed Ruff E501 on three report strings, fixed in 0770194495c7e67afcfa9f87c08263f81a8a8b94 without changing logic. [CI run 16](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51193674254) completed SUCCESS. Python 3.12.16: 109 tests in 2.79s; Python 3.13.18: 109 in 2.08s. Ruff and frozen lock checks succeeded. 36 additional tests relative to Phase 3. No new dependencies.
- Fresh CDC download, offline replay, phase 3 merge replay, and exact comparison to published Phase 3 JSON passed. Phase 4 performed twice, both JSON and Markdown byte-identical and CSV SHA-256 identical; exact numeric/Boolean/string CSV round-trip. No tracked data/results. Output 9254×87, 4442953 bytes; SHA-256 e4c8b6cb1ce62fef44b578f506eadb4cda8031069730c7b1794d4bb538d314d4. Phase 3 input SHA-256 a1e32d9e668d8d53fd799f3c0c64481868c6741280b3287f299bdac131eddfba.
- Primary sequential flow: 9254 -> 8704 (550 not design eligible) -> 5265 (3439 below 20 or unknown age) -> 4986 (279 no valid positive BP pair) -> 4973 (13 unknown medication) -> 4932 (41 missing weekday sleep) -> 4315 (617 missing M2 covariates). Extended 4262. All 8704 design-eligible records retained and each reported domain contains 15 strata and 30 nested PSU pairs, no singleton observed strata. Not final variance degrees of freedom.
- Primary sleep categories: short 1101, reference 2743, long 471. Sensitivity domains: uncensored weekday 4285, weekend 4311, >=2 valid pairs 4273, exclude known pregnancy 4273, zero-inclusive BP 4324, age >=18 first-three benchmark 5169. These are unweighted domain counts only, not prevalence or association estimates. Benchmark not exact NCHS replication, public pregnancy limited.
- Independent CDC frequency gates passed: medication yes 1650/no 4498; smoking never 3497/former 1338/current 1021; weekday censor 27/13, weekend 12/31; pregnancy known positive 55. Medication negative paths 4014 (no diagnosis), 192 (no advice), 292 observed no; 13 unknown responses. Adult examined domain: 87 zero DBP pairs, 80 medication-only positives without primary valid BP; no nonzero inconsistent or partial pairs. Raw codes and full spine retained. No clinically motivated imputation or weight rescaling.
- Aggregate reports extracted verbatim from final job logs, verified Git blob hashes JSON d3507aad8416d665ed2ee1eb19600b56b8b37f28, Markdown b5ece331ff3ba7b195c038630338226160c12bb4; published under docs/evidence/phase4_cohort.*. Participant-level outputs remain ignored and are not uploaded. Both preceding Phase 4 commits authored and committed by Gaith2000korchid; no co-author trailers. Contributors UI not directly inspected; no other repository changed.
- Phase 4 VALIDATED (derivation and cohort construction, not inference). Phase 0 VALIDATED_PROVISIONAL; Phases 1–3 VALIDATED; Phases 5–13 NOT_STARTED. Real processing was executed on GitHub Actions. Phase 5 must build the R survey design on all eligible records, then subset by domain; calculate weighted estimates with design-based uncertainty, not raw percentages. No prevalence/OR results yet.

## 2026-12-23 — Phase 5 implementation

- Baseline 00f171058fe1f7bd0a16fd35d2e929b954579483. Added R survey design and descriptive inference, Python independent full-design Taylor verification, Table 1, benchmark direct age standardization, deterministic SVG figures and known-answer tests. CDC standard weights derived from Statistical Notes 20 Table 1 before observing results. CI installs R 4.5.2 / survey 4.5, captures session versions, executes real analysis twice; R transitive dependencies not yet locked. Phase 5 IMPLEMENTED, awaiting CI.

## 2026-12-23 — Phase 5 acceptance

- Implementation 003209b7debebcc6796d0a0d39e8c83698e933f6; CI run 18 failed Ruff line length. Fixed in 2a7f1098afafdb5710bfbd2c247a8866db3d21d0. [CI run 19](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51197555398) completed SUCCESS: Python 3.12.16 114 tests in 3.11s, Python 3.13.18 114 tests in 2.74s, both Ruff and locked installs passed. Five additional Python tests; R survey known-answer checks passed. Fresh CDC ingestion, frozen Phase 3 and 4 evidence comparisons, and descriptive replay passed. Five core outputs (CSV, JSON, Markdown, both SVG) byte-identical across two analyses in the same runner. R session recorded: R 4.5.2, survey 4.5. Python lock unchanged; transitive R dependencies not fully locked, so cross-environment bitwise reproducibility not established.
- R design N=8704, 15 strata, 30 nested PSUs, design df=15. Primary N=4315. Table 1 includes 80 rows; six hypertension prevalence estimates and five benchmark estimates. All 91 weighted estimates/SEs independently verified using Python full-design Taylor influence functions; no suppressed estimates under project screening rules. Maximum absolute point difference 4.547473508864641e-13, maximum absolute SE difference 3.552713678800501e-15. Denominators checked. R/Python agreement is not independent clinical validation; project reliability rules are not full NCHS publication criteria.
- Primary weighted prevalence: overall 48.9415762107589% (46.1194327073641–51.7704827536853), short 50.4007972661329% (46.1882881950523–54.6076238547597), reference 47.3602657110091% (44.4550930276736–50.2834224003128), long 56.0974870031351% (47.1704097013101–64.6466602885774). Available adult outcome N=4973, 49.1960136704036%; extended N=4262, 48.6413267474365%. No adjusted contrasts or causal claims. Table 1: age 48.24 years, BMI 29.84 kg/m2 (N=4262; 53 missing), SBP 123.63 and DBP 72.73 mmHg, weighted current antihypertensive medication 23.73% overall.
- Approximate benchmark N=5169: crude 48.2569240471638% (45.4836390857369–51.0409887476735), CDC 48.2%, +0.056924 pp; age-standardized 45.5472646633982% (42.6001709019762–48.5258781910056), CDC 45.4%, +0.147265 pp. Standard population counts 85671,72816,45364 thousand, joint Taylor variance. Same source cycle; not independent replication, not exactly CDC N=5199 due to protocol/eligibility differences. No target-driven tuning.
- Six aggregate evidence files extracted from CI logs and individually matched Git blob hashes: estimates.csv c9142b6ff81e2654b68f94265b5b9f6912e52305; verification.json 1ac58dcdc83eb5500d9cc622ca1660fe2777f7e6; report.md 4a52eef7372649b5fff1de95f194184fb16e395c; prevalence.svg ca62b9508662b0af98eb7058bacc12db98546eb9; benchmark.svg 88816c364075236a9ab83bcba94e4ff538312488; r_session.txt f63f7e949444a1a16d45165057b7e4993a5ffd9a. Published only aggregate evidence under docs/evidence/phase5/. Narrow gitignore exception for that specific aggregate CSV; individual data still ignored. Both preceding Phase 5 commits verified author and committer Gaith2000korchid. No co-author trailers. No other repository changed. Contributors UI not directly inspected.
- Phase 5 VALIDATED (descriptive analysis only); Phase 0 VALIDATED_PROVISIONAL, Phases 1–4 VALIDATED; Phases 6–13 NOT_STARTED. Regression, adjusted estimates and formal sensitivity analyses remain future work. Real processing ran on GitHub Actions, not the local PC.

## 2026-12-23 — Phase 6 implementation

- Baseline ae7dcba85e0aece9977e56791ce42f1918391afc. Implemented protocol M0–M4 plus M2 on extended domain; svyglm Taylor inference with design/residual df, global Wald tests, diagnostics, natural spline contrasts against 8h, independent NumPy weighted IRLS, forest and spline figures. No new Python dependencies. Phase 6 IMPLEMENTED, awaiting CI.

## 2026-12-23 — Phase 6 acceptance

- Implementation a49fe8dcbea81e0af33e20873506ef6e3a0a13a8; wrapped one overlong SVG markup line in 46ad3f9ec610b03b30cc0a2f4cc432a7e1cd3f38. [CI run 22](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51199435101) completed SUCCESS: Python 3.12.16 118 tests in 2.78s; Python 3.13.18 118 tests in 3.22s; Ruff and locked Python dependencies verified. Four new Python tests, R known-answer contrast checks passed. Fresh CDC ingestion, frozen quality/cohort and Phase 5 numerical evidence comparison passed. All nine core regression outputs compared byte-for-byte across two runs; R session recorded (4.5.2, survey 4.5).
- Six model fits converged in four iterations, no recorded warnings. M0/M1/M2 N=4315 events=2421; M2_extended/M3 N=4262 events=2377; M4 N=4285 events=2403. Design df=15 for each; residual df 13,11,3,3,0,2 respectively. Model ranks 3,5,13,13,16,14; M3 covariance rank 15 vs 16 parameters, residual df=0. No residual-df inference for M3; design-df tests exploratory. M2/M4 low residual df; explicitly flagged. R ordinary weighted GLM point-estimate agreement; independent NumPy IRLS checked 50 categorical coefficients, max absolute log-OR difference 3.561639871918487e-11. Full independent covariance/inference and spline basis verification remain Phase 7.
- Primary M2 short vs 7–9h OR 0.997 (0.831–1.195), design-df p=0.9706, residual-df p=0.9725; long OR 1.153 (0.804–1.654), p=0.4128, residual-df p=0.4614. Global sleep Wald p=0.6807689484 (residual df alternative 0.7044888488). M0 short OR 1.129 (0.980–1.301), long 1.420 (0.974–2.071); M1 1.114 (0.947–1.310), 1.263 (0.902–1.770). M2_extended 1.000 (0.829–1.207), 1.157 (0.806–1.660); M3 0.963 (0.792–1.170), 1.238 (0.899–1.706). No sleep categorical contrast significant at nominal 0.05. These are prevalence odds ratios, not risks or causal effects. No evidence of significance is not evidence of equivalence or absence.
- M4 natural cubic spline df=3; internal knots 7 and 8 h; boundary knots 3 and 13.5 h; 43 grid points, reference 8 h exactly OR=1. Overall sleep Wald p=0.6220257329 (residual-df p=0.6719759827). This is an overall association test, not a nonlinear-vs-linear test. Pointwise intervals widen at sparse tails (one observed participant at 13.5 h); no extrapolation or simultaneous inference. Standardized adjusted prevalence and formal nonlinear comparison not performed in Phase 6. Sensitivity analyses reserved for Phase 8.
- Ten aggregate evidence files recovered verbatim from final CI logs and each Git blob verified. Published under docs/evidence/phase6/. Narrow ignore exceptions for the five aggregate CSVs only; participant-level outputs ignored and not uploaded. Both preceding Phase 6 commits author and committer Gaith2000korchid, no co-author trailers. No other repository changed. Contributors UI not directly inspected.
- Phase 6 VALIDATED for implementation and real execution, independent covariance validation pending Phase 7; Phase 0 VALIDATED_PROVISIONAL; Phases 1–5 VALIDATED; Phases 7–13 NOT_STARTED. R transitive dependency lock and cross-environment reproducibility remain pending. Results generated on GitHub Actions, not the local PC.

## 2026-12-23 — Phase 7 implementation

- Baseline d612754e7729f6bf7ed45a19247894979f035023, CI #23 succeeded. Independent full-design Taylor sandwich, t/F distributions, natural spline basis and covariance export; synthetic known-answer tests. Phase 7 IMPLEMENTED, awaiting CI.
