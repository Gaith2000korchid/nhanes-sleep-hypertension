# Phase 10 — aggregate research dashboard

Start from the repository root:

```bash
uv sync --locked --no-dev --group dashboard
uv run --locked --no-dev --group dashboard streamlit run app.py
```

Open the loopback-only local URL printed by Streamlit. Do not expose this service publicly; the optional dashboard still has one advisory without a listed fix. The application uses the frozen Phase 9 aggregate snapshot; it does not require R, participant records, CDC network access, or a fresh analysis. Phase 10 used Streamlit 1.51.0. The Phase 12 security update pins Streamlit 1.69.0, Altair 5.5.0, Pillow 13.0.0 and PyArrow 26.0.1; the Phase 12 development group included it. The final security review separates the dashboard from the default developer environment; explicitly select --group dashboard for dashboard tests.

## Views

- Overview: cohort flow, design and primary weighted prevalence.
- Descriptive statistics: prevalence with intervals, Table 1 population/variable filters, benchmark.
- Regression: model selection, design/residual-df switch, logarithmic forest plot, coefficients and diagnostics.
- Continuous sleep: spline and support counts, displayed range filter, nonlinear Wald test.
- Sensitivity: variant/contrast filters, inference convention, selection diagnostics.
- Adjusted prevalence: predictive margins, percent and percentage-point differences.
- Provenance: source hashes, numerical audit, R session and report/manifest downloads.

All displayed results are precomputed; filters do not redefine domains or fit models. Missing residual inference is not replaced with design-df inference. Suppressed Table 1 estimates are masked. The report manifest hashes all 22 aggregate inputs and the report itself; the app fails closed if they differ. CSV downloads contain only selected aggregate outputs, not participant data. The interface is English, with explicit exploratory and noncausal interpretation limits. No personal data uploads, backend write operations or hosting are configured.

## Validation

```bash
uv sync --locked --group dashboard
uv run --locked --group dashboard pytest tests/test_dashboard.py -q
```

The Streamlit AppTest suite exercises all pages, filters, empty selections, non-estimable residual inference, tampered evidence and chart encoding. CI also starts the actual headless Streamlit server and checks its local health endpoint. AppTest checks rendered widget state, not pixel-level visual rendering. Use the local browser for visual review. The dashboard is not a clinical decision tool.

## Verified execution

[CI run 35](https://github.com/Gaith2000korchid/nhanes-sleep-hypertension/actions/runs/51319710646) passed all five jobs. The full suite passed 149 tests on Python 3.12 and 3.13, the dedicated dashboard suite passed 14 tests, the real Streamlit process responded HTTP 200, and all prior analytical stages succeeded. See [verification record](evidence/phase10/verification.json). All 38 prior evidence files are unchanged. The application is intended for local use; no public deployment or browser visual review has been performed.
