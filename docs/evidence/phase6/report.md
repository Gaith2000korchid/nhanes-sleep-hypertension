# Phase 6 — survey-weighted logistic regression

Prevalence odds ratios; not risk ratios or causal effects.
Design df=15; residual-df inference is also reported when positive.
M2 is primary; M3/M4 exploratory; pointwise intervals, no multiplicity correction.

| Model | Contrast | N | OR | 95% CI | p | Residual-df p |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| M0 | short | 4315 | 1.129 | 0.980–1.301 | 0.08661 | 0.08968 |
| M0 | long | 4315 | 1.420 | 0.974–2.071 | 0.06613 | 0.06905 |
| M1 | short | 4315 | 1.114 | 0.947–1.310 | 0.1779 | 0.1852 |
| M1 | long | 4315 | 1.263 | 0.902–1.770 | 0.16 | 0.1674 |
| M2 | short | 4315 | 0.997 | 0.831–1.195 | 0.9706 | 0.9725 |
| M2 | long | 4315 | 1.153 | 0.804–1.654 | 0.4128 | 0.4614 |
| M2_extended | short | 4262 | 1.000 | 0.829–1.207 | 0.9985 | 0.9986 |
| M2_extended | long | 4262 | 1.157 | 0.806–1.660 | 0.4047 | 0.4542 |
| M3 | short | 4262 | 0.963 | 0.792–1.170 | 0.685 | NA |
| M3 | long | 4262 | 1.238 | 0.899–1.706 | 0.1754 | NA |

## Diagnostics

See diagnostics.csv for convergence, ranks, degrees of freedom and warnings.
Low residual degrees of freedom limit inference; M3 may have no residual df.
Spline is an adjusted conditional OR contrast against 8 h, not adjusted prevalence.
No formal nonlinear-versus-linear test or standardized prevalence in this phase.
Formal independent covariance validation is reserved for Phase 7.

- categorical_coefficients_checked: 50
- max_abs_log_or_difference: 3.561639871918487e-11
- models: 6
- spline_grid_points: 43
- spline_reference_hours: 8
- covariance_validation: Phase 7 pending
