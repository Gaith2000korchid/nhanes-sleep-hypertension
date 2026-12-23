# Phase 7 — independent statistical audit

Independent NumPy IRLS, full-design Taylor score sandwich,
R GLM stopping/working-weight convention reconstructed independently.
incomplete-beta t/F probabilities and natural truncated-power spline basis.

| Model | Parameters | Covariance cells | Max covariance error | Max inference error | Max Wald error |
| --- | ---: | ---: | ---: | ---: | ---: |
| M0 | 3 | 9 | 6.33e-17 | 4e-15 | 8.88e-16 |
| M1 | 5 | 25 | 1.67e-16 | 7.77e-15 | 3.44e-14 |
| M2 | 13 | 169 | 3.09e-15 | 4.84e-14 | 1.18e-14 |
| M2_extended | 13 | 169 | 2.76e-15 | 4.77e-14 | 1.19e-14 |
| M3 | 16 | 256 | 1.02e-14 | 3.75e-14 | 2.75e-14 |
| M4 | 14 | 196 | 1.88e-13 | 1.03e-12 | 1.47e-14 |

M3 remains exploratory: covariance rank is limited and residual df=0.
Numerical agreement is not clinical validation or proof of no association.
Spline intervals are pointwise; sensitivity analyses remain separate.
