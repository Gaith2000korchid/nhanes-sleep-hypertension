# Phase 8 — sensitivity and standardized prevalence

Exploratory analyses; no multiplicity correction or causal interpretation.

| Variant | N | Contrast | OR (95% CI) | p |
| --- | ---: | --- | --- | ---: |
| primary | 4315 | short | 0.997 (0.831–1.195) | 0.9706 |
| primary | 4315 | long | 1.153 (0.804–1.654) | 0.4128 |
| threshold_140_90 | 4315 | short | 1.230 (0.938–1.615) | 0.1247 |
| threshold_140_90 | 4315 | long | 1.385 (0.947–2.027) | 0.08779 |
| first_three | 4313 | short | 0.998 (0.826–1.205) | 0.9782 |
| first_three | 4313 | long | 1.147 (0.804–1.637) | 0.4229 |
| two_pairs | 4273 | short | 1.001 (0.834–1.201) | 0.9929 |
| two_pairs | 4273 | long | 1.160 (0.809–1.662) | 0.3945 |
| zero_diastolic | 4324 | short | 1.004 (0.835–1.206) | 0.9656 |
| zero_diastolic | 4324 | long | 1.159 (0.806–1.668) | 0.3995 |
| zero_diastolic_common | 4315 | short | 1.004 (0.836–1.207) | 0.9607 |
| zero_diastolic_common | 4315 | long | 1.161 (0.807–1.669) | 0.3959 |
| exclude_pregnancy | 4273 | short | 0.991 (0.825–1.190) | 0.9133 |
| exclude_pregnancy | 4273 | long | 1.177 (0.808–1.714) | 0.3695 |
| weekend | 4311 | short | 1.261 (0.878–1.811) | 0.1921 |
| weekend | 4311 | long | 1.320 (1.002–1.739) | 0.0482 |
| weekday_common | 4302 | short | 0.998 (0.828–1.202) | 0.9804 |
| weekday_common | 4302 | long | 1.127 (0.778–1.634) | 0.5015 |
| weekend_common | 4302 | short | 1.273 (0.884–1.833) | 0.1785 |
| weekend_common | 4302 | long | 1.320 (1.000–1.742) | 0.04976 |
| M0_complete | 4315 | short | 1.129 (0.980–1.301) | 0.08661 |
| M0_complete | 4315 | long | 1.420 (0.974–2.071) | 0.06613 |
| M0_available | 4932 | short | 1.141 (0.974–1.337) | 0.09626 |
| M0_available | 4932 | long | 1.376 (1.002–1.891) | 0.04901 |
| M1_complete | 4315 | short | 1.114 (0.947–1.310) | 0.1779 |
| M1_complete | 4315 | long | 1.263 (0.902–1.770) | 0.16 |
| M1_available | 4932 | short | 1.136 (0.973–1.328) | 0.1002 |
| M1_available | 4932 | long | 1.233 (0.925–1.644) | 0.1419 |
| M2_extended | 4262 | short | 1.000 (0.829–1.207) | 0.9985 |
| M2_extended | 4262 | long | 1.157 (0.806–1.660) | 0.4047 |
| M3_extended | 4262 | short | 0.963 (0.792–1.170) | 0.685 |
| M3_extended | 4262 | long | 1.238 (0.899–1.706) | 0.1754 |

## Nonlinearity

Wald F(2, 15) = 0.86485; p=0.44109.
Tests only the two nonlinear terms, not the overall sleep effect.

## M2 predictive margins

Standardized to the weighted M2 complete-case covariate distribution.
Differences are percentage points versus reference, not causal effects.

| Kind | Sleep | Estimate (% or pp) | 95% CI |
| --- | --- | ---: | --- |
| prevalence | reference | 48.70 | 46.14–51.27 |
| prevalence | short | 48.64 | 44.27–53.03 |
| prevalence | long | 51.44 | 44.21–58.62 |
| difference | short | -0.06 | -3.56–3.43 |
| difference | long | 2.74 | -4.18–9.66 |

## Interpretation limits

M3 has zero residual df; exploratory design-df inference only.
Available-case comparison is not imputation or a missing-not-at-random correction.
Margins are model-based and standardized within selected complete cases.

## Independent checks

- status: pass
- variants: 16
- contrasts: 32
- max_abs_log_or_error: 1.887379141862766e-15
- max_abs_se_error: 3.9968028886505635e-15
- max_abs_inference_error: 6.394884621840902e-14
- max_abs_wald_error: 5.3734794391857577e-14
- baseline_max_error: 1.9984014443252818e-15
- nonlinear_max_error: 2.964295475749168e-14
- margin_max_abs_error: 8.160139230994901e-13
- margin_covariance_max_error: 6.919378264802489e-16
