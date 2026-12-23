# Phase 10 — aggregate research dashboard

Start from the repository root:

```bash
uv sync --locked --no-dev --group dashboard
uv run --locked --no-dev --group dashboard streamlit run app.py
```

Open the local URL printed by Streamlit. The application uses the frozen Phase 9 aggregate snapshot; it does not require R, participant records, CDC network access, or a fresh analysis. The dashboard dependency group pins Streamlit 1.51.0 and Altair 5.5.0; the development group includes it so the standard test command runs the application tests.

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
uv sync --locked
uv run --locked pytest tests/test_dashboard.py -q
```

The Streamlit AppTest suite exercises all pages, filters, empty selections, non-estimable residual inference, tampered evidence and chart encoding. CI also starts the actual headless Streamlit server and checks its local health endpoint. AppTest checks rendered widget state, not pixel-level visual rendering. Use the local browser for visual review. The dashboard is not a clinical decision tool.
