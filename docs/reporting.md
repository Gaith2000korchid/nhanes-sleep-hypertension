# Phase 9 — scientific reporting

Generate a self-contained English HTML report from the published, audited aggregate snapshot:

```bash
uv run --locked python -m nhanes_sleep.reporting
```

Open results/report/report.html in a browser. No R installation or individual records are needed in this mode. For freshly executed pipeline results use `--live` after phases 2–8, optionally with `--root` and `--out`. Both modes validate completeness, audit status and primary-estimate consistency. The report includes all Table 1 cells with available counts and CIs, all sleep contrasts and sensitivity contrasts, survey diagnostics, nonlinear test, predictive margins, cohort flow, CDC benchmark, six embedded SVGs, discussion, limitations, references and source fingerprints. The adjacent manifest records exact input and output SHA-256 hashes. No external assets, scripts or timestamps in the generated report. The HTML is not a peer-reviewed publication. Interpretation text is specific to the frozen NHANES 2017–2018 protocol and must be reviewed if inputs or methods change.

CI renders the published snapshot twice in a separate offline reporting job, checks exact equality, uploads HTML and manifest, and also renders the live outputs in the real-data workflow. No new dependencies. Only aggregate publication artifacts may be committed.

## Verified publication

[CI run 32](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51313851487) succeeded for snapshot and live reporting. Download [report.html](evidence/phase9/report.html) and open it locally, with no external assets required. The [manifest](evidence/phase9/report_manifest.json) records 22 input hashes and the exact report digest. Automated tests checked structure, escaping, failed-audit rejection, primary estimates, figures and reproducibility. Browser visual inspection was not performed. The live report is available as a workflow artifact, not committed. All prior statistical evidence is unchanged.
