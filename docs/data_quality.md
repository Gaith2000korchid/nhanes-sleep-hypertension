# Phase 3 — raw data quality and merge

After ingesting the frozen official sources, run from the repository root:

```bash
uv run --locked nhanes-sleep quality
```

This command is offline. It rechecks the SHA-256, byte length, source URL, expected row count and ordered columns against the tracked phase 2 source reference before parsing. It never uses an unverified source or downloads implicitly.

## Data contract

- DEMO_J is the left-join spine. All six files must have unique, nonmissing, positive integral SEQN keys; component keys must exist in DEMO_J. Duplicate keys, orphan keys, schema mismatches, column collisions and nonfinite numeric values fail closed.
- The join projects only the protocol's 27 raw columns (including SEQN). Five Boolean presence flags identify component membership. Extra source columns remain in the original XPT files. No field is recoded, imputed or used to exclude respondents here.
- Every join is validated one-to-one. The row count and key set of DEMO_J must be preserved. Projected raw values are checked exactly against each source, including blanks. Output is sorted by SEQN.
- Missingness distinguishes source-row absence, blank fields within present source rows, and nonmissing fields. Raw response codes such as 7/9 are not treated as missing by this stage. The report includes raw age, exam status, weight and design-ID diagnostics; they are not final analytic eligibility rules.

## Outputs

- data/processed/merged_raw.csv — ignored, participant-level intermediate; 27 numeric columns and five presence flags. CSV was chosen to avoid adding a new dependency in this phase; the code verifies exact numeric/Boolean round-trip with the pinned pandas reader. Later storage format may be revised.
- results/qc/data_quality.json — ignored, machine-readable aggregate QC; input SHA-256 values, source coverage, per-variable missingness, raw design diagnostics and output SHA-256.
- results/qc/data_quality.md — ignored, readable aggregate report.

Each output is atomically replaced only after checks succeed, but the three replacements are not one transaction. Do not run concurrent writers against the same directory. The CSV and any respondent identifiers are never committed or uploaded as workflow artifacts. Only aggregate report evidence is published.

Real CI runs the merge twice on a fresh acquisition and compares the two JSON/Markdown reports and CSV SHA-256. It also checks that no tracked files exist under data/ or results/. Scientific derivations and survey domains are deferred to Phase 4; neither source coverage nor raw age counts are the analytic cohort.
