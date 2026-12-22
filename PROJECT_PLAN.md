# Project plan

Owner: Gaith Korchid. Scope: a personal, AI-assisted epidemiology portfolio project; no clinical deployment.

| Phase | Deliverable | Acceptance gate |
| --- | --- | --- |
| 0 | Protocol and literature review | Review codebooks, study question, definitions, survey methods and documented decisions before modeling |
| 1 | Python package, configuration and reproducible environment | Install from lockfile; CLI smoke test; lint |
| 2 | Official XPT ingestion | Source manifest, hashes, deterministic cache and read tests |
| 3 | Schema and merge QC | Unique SEQN, demographic spine preserved, validation reports |
| 4 | Cohort and derivations | Tested missing/skip rules, BP and sleep boundaries, survey-domain indicators and actual cohort flow |
| 5 | Descriptive statistics | Weighted estimates and valid design-based CIs; compare compatible published prevalence |
| 6 | Regression | Survey-weighted adjusted ORs, diagnostics and complete-case domains |
| 7 | Statistical validation | Known-answer fixtures and independent checks of estimates and uncertainty |
| 8 | Sensitivity analyses | Alternate threshold, readings, weekend duration, missingness and nonlinear exposure |
| 9 | Reporting | Deterministic tables, plots and HTML report with provenance |
| 10 | Streamlit | Read-only presentation of validated aggregate outputs |
| 11 | Nextflow and Docker | Pinned environment; end-to-end single-command execution |
| 12 | CI and tests | Synthetic integration, real-data execution separately evidenced, documented failures |
| 13 | Final audit | Review code, actual results, limitations, commit attribution, README and accurate CV wording |

## Working rules

- Statistical analysis plan is versioned before fitting models; changes are dated and justified.
- Maintain PROGRESS.md with implemented, tested and executed status separately.
- No fabricated results; no individual-level data or credentials in Git.
- No other repository is in scope. Use the connected owner's account, no bot-authored commits or co-author trailers; inspect resulting commit metadata.
- AI assistance does not substitute for owner review or independent scientific validation.
