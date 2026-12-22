# Phase 2 — source acquisition

The fixed catalogue contains six official CDC public-use XPT files for NHANES 2017–2018. Codebook totals are checked during parsing; numeric fields remain unrecoded. No survey weighting, joins or analytic population construction are performed here.

Run from repository root:

```bash
uv sync --locked
uv run --locked nhanes-sleep ingest --reference-manifest docs/evidence/nhanes_2017_2018_manifest.json
uv run --locked nhanes-sleep ingest --offline --reference-manifest docs/evidence/nhanes_2017_2018_manifest.json
```

- Raw files and per-file metadata are stored in data/raw/2017-2018 (ignored).
- The manifest is written atomically to results/qc/source_manifest.json only after all six sources pass. It contains metadata, not respondent records.
- Default mode uses verified local cache if present, otherwise downloads from the fixed HTTPS CDC source. The offline mode never downloads. Use --refresh explicitly to replace a cache; a failed validation preserves the prior raw file. Concurrent writers to the same cache directory are not supported.
- SHA-256 detects byte changes relative to the captured metadata; this is not a CDC-signed checksum. A separately versioned reference manifest permits exact byte and schema comparison using --reference-manifest PATH.
- Downloads are bounded in size, time and retry count. Non-XPT responses, missing required columns, unexpected row counts and nonnumeric required columns fail closed. No alternate mirror is silently substituted.
- The complete XPT is read with pandas, preserving raw codes and missingness. Phase 3 will handle respondent-level key and join QC, Phase 4 clinical derivations.
- GitHub Actions uses only aggregate file metadata for evidence. Raw data and participant-level artifacts are neither committed nor uploaded.

Published codebook reference totals: DEMO_J 9254, SLQ_J 6161, BPX_J 8704, BPQ_J 6161, BMX_J 8704, SMQ_J 6724. These are expected file rows, not independent participant counts or analytic cohort size.

## Captured source snapshot

[Manifest from CI run 6](evidence/nhanes_2017_2018_manifest.json) is a versioned reference for all six official files. It is an observed SHA-256 snapshot, not an independently published CDC checksum. The real-ingestion CI job requires it on a fresh download and offline replay; expected source changes must be reviewed explicitly. The first run downloaded 9,665,440 bytes and replayed all six files from cache with a byte-identical manifest.

The local execution environment could not resolve CDC DNS; the real retrieval and test execution were performed on GitHub-hosted Linux runners. Source data are not retained as workflow artifacts.
