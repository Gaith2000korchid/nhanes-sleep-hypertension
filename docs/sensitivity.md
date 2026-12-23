# Phase 8 — sensitivity analyses

Run after the frozen cohort: `uv run --locked python -m nhanes_sleep.sensitivity`.
No source or cohort changes. All estimates use the full survey design before domain restriction. M2 remains primary; additional contrasts exploratory, no multiplicity correction.

Variants: 140/90 threshold, first three valid positive pairs within primary domain, at least two valid pairs, zero-inclusive DBP (expanded and same-domain), exclusion of known pregnancy, weekend sleep (own domain and shared weekday/weekend domain), M0/M1 available-case versus common complete-case domains, M2/M3 extended comparison. Missingness is evaluated by available-case comparison and selection diagnostics, not imputation. Do not equate p>0.05 with equivalence. Primary and M3 residual-df limitations retained.

Nonlinearity: independently span the fitted natural spline by a linear term and two truncated-power nonlinear terms; test the latter jointly with design-based Wald F (and residual df alternative). Verify fitted probabilities against the original ns basis. Distinct from M4 overall sleep test.

Predictive margins (M2): set each respondent's sleep category in turn, retain their covariates, and average predicted probabilities over the survey-weighted complete-case domain. Full joint Taylor influence includes both empirical covariate distribution and coefficient estimation, including their covariance. Contribution is w*(p_i-margin)/sum(w) plus score multiplied by inverse information and weighted mean prediction gradient. Aggregate by strata/PSUs with zero contributions outside domain. Use logit-delta Student intervals for prevalence, identity-scale Student intervals for differences. Python independently reconstructs margins and covariance; R synthetic group-only fit checks against survey means. See Graubard & Korn (1999), https://doi.org/10.1111/j.0006-341X.1999.00652.x. These are descriptive model-standardized prevalence estimates, not intervention effects.

Only aggregate outputs published. No new dependencies. Within-run deterministic replay. Independently check all sleep coefficient and SE contrasts, nonlinear test, and margin covariance. Full Phase 7 covariance audit still applies to frozen primary models.

Additional independent checks compare Student intervals, p-values, joint Wald tests, residual-df alternatives and the frozen M2 estimate. A second SVG displays the marginal prevalence with uncertainty.
