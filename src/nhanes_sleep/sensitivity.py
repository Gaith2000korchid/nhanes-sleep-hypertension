"""Independent audit and reporting of Phase 8 sensitivity analyses."""

import argparse
import html
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from nhanes_sleep.descriptive import load_cohort
from nhanes_sleep.ingestion import _atomic_write, _json_bytes
from nhanes_sleep.regression import irls, matrix
from nhanes_sleep.statistical_audit import (
    compare,
    critical,
    f_p,
    glm_iteration,
    inference,
    natural,
    sandwich,
    t_p,
)

VARIANTS = (
    "primary", "threshold_140_90", "first_three", "two_pairs", "zero_diastolic",
    "zero_diastolic_common", "exclude_pregnancy", "weekend", "weekday_common",
    "weekend_common", "M0_complete", "M0_available", "M1_complete", "M1_available",
    "M2_extended", "M3_extended",
)


def masks(raw):
    p = raw.primary_complete_case
    both = p & raw.weekend_complete_case
    return dict(zip(VARIANTS, (
        p, p, p & raw.hypertension_first3.notna(), raw.two_pair_domain,
        raw.zero_inclusive_domain, p, raw.exclude_pregnancy_domain,
        raw.weekend_complete_case, both, both, p, raw.m0_available, p,
        raw.m1_available, raw.extended_complete_case, raw.extended_complete_case,
    ), strict=True))


def psu_cov(u, keys):
    result = np.zeros((u.shape[1], u.shape[1]))
    for h in np.unique(keys[:, 0]):
        take = keys[:, 0] == h
        psus = np.unique(keys[take, 1])
        if len(psus) < 2:
            raise ValueError("Singleton stratum")
        totals = np.array([u[take & (keys[:, 1] == j)].sum(axis=0) for j in psus])
        center = totals - totals.mean(axis=0)
        result += len(psus)/(len(psus)-1) * center.T @ center
    return result


def margin_calculation(sample, keys, mask):
    x = matrix(sample, "M2").to_numpy()
    y, w = sample.hypertension_130_80.to_numpy(), sample.WTMEC2YR.to_numpy()
    b = irls(x, y, w)
    mu = 1/(1+np.exp(-(x@b)))
    H = x.T @ ((w*mu*(1-mu))[:, None]*x)
    score = (w*(y-mu))[:, None]*x
    values = []
    u = np.zeros((len(keys), 3))
    for i, group in enumerate(("reference", "short", "long")):
        xx = matrix(sample.assign(sleep_weekday_category=group), "M2").to_numpy()
        pred = 1/(1+np.exp(-(xx@b)))
        p = float(np.average(pred, weights=w))
        gradient = xx.T @ (w*pred*(1-pred))/w.sum()
        u[mask, i] = w*(pred-p)/w.sum()+score@np.linalg.solve(H, gradient)
        values.append(p)
    return np.array(values), psu_cov(u, keys)


def audit(raw, out):
    rows = pd.read_csv(out/"sensitivity.csv")
    diagnostics = pd.read_csv(out/"diagnostics.csv").set_index("variant")
    nl = pd.read_csv(out/"nonlinearity.csv").iloc[0]
    pm = pd.read_csv(out/"margins.csv")
    cov = pd.read_csv(out/"margin_covariance.csv", index_col=0)
    keys = raw[["SDMVSTRA", "SDMVPSU"]].to_numpy()
    if tuple(diagnostics.index) != VARIANTS or len(rows) != 2*len(VARIANTS):
        raise ValueError("Unexpected variant set")
    errors, se_errors, inference_errors, wald_errors = [], [], [], []
    for name, mask in masks(raw).items():
        r = rows[rows.variant.eq(name)].set_index("group").loc[["short", "long"]]
        d = diagnostics.loc[name]
        sample = raw.loc[mask].copy()
        exposure, outcome, model = r.iloc[0][["exposure", "outcome", "model"]]
        sample["sleep_weekday_category"] = sample[exposure]
        if not r.n.eq(len(sample)).all() or d.n != len(sample):
            raise ValueError("Sensitivity denominator mismatch")
        if not r.events.eq(sample[outcome].sum()).all():
            raise ValueError("Sensitivity outcome mismatch")
        if list(r.group_n) != [int(sample[exposure].eq(g).sum()) for g in r.index]:
            raise ValueError("Exposure denominator mismatch")
        x = matrix(sample, model).to_numpy()
        y, w = sample[outcome].to_numpy(), sample.WTMEC2YR.to_numpy()
        b, previous, iterations = glm_iteration(x, y, w)
        V = sandwich(x, y, w, b, keys, mask.to_numpy(), previous_mu=previous)
        errors.append(compare(name, b[1:3], r.log_or))
        se_errors.append(compare(name+" SE", np.sqrt(np.diag(V))[1:3], r.se))
        bb, vv = b[1:3], V[1:3, 1:3]
        se = np.sqrt(np.diag(vv))
        fields = ["log_or", "se", "or", "lower", "upper", "p"]
        inference_errors.append(compare(name+" inference", inference(bb, se, 15), r[fields]))
        F = float(bb @ np.linalg.solve(vv, bb)/2)
        wald_errors.append(compare(name+" Wald", [F, f_p(F, 2, 15)], [d.global_F, d.global_p]))
        rd = int(d.residual_df)
        residual = r[["residual_lower", "residual_upper", "residual_p"]]
        if rd > 0:
            compare(name+" residual inference", inference(bb, se, rd)[:, 3:], residual)
            compare(name+" residual Wald", f_p(F, 2, rd), d.global_residual_p)
        elif not residual.isna().all().all() or not pd.isna(d.global_residual_p):
            raise ValueError("Invalid residual-df inference")
        if not ((r.lower <= r["or"]) & (r["or"] <= r.upper) & r.p.between(0, 1)).all():
            raise ValueError("Invalid sensitivity inference")
        if d.design_df != 15 or iterations != d.iterations:
            raise ValueError("Design or convergence discrepancy")
    previous_primary = pd.read_csv("docs/evidence/phase6/coefficients.csv")
    previous_primary = previous_primary.loc[
        previous_primary.model.eq("M2")
        & previous_primary.term.str.startswith("sleep_weekday_category")
    ]
    baseline = rows[rows.variant.eq("primary")]
    baseline_error = compare("frozen M2", baseline[fields], previous_primary[fields])
    mask = raw.continuous_domain.to_numpy()
    sample = raw.loc[mask]
    hours = sample.sleep_weekday_hours.to_numpy()
    knots = np.r_[hours.min(), np.quantile(hours, [1/3, 2/3]), hours.max()]
    X = matrix(sample, "M2").drop(columns=[
        "sleep_weekday_categoryshort", "sleep_weekday_categorylong"
    ]).to_numpy()
    x = np.column_stack((X, natural(hours, knots)))
    y, w = sample.hypertension_130_80.to_numpy(), sample.WTMEC2YR.to_numpy()
    b, previous, _ = glm_iteration(x, y, w)
    V = sandwich(x, y, w, b, keys, mask, previous_mu=previous)
    F = float(b[-2:] @ np.linalg.solve(V[-2:, -2:], b[-2:])/2)
    nonlinear_error = compare("nonlinear F/p", [F, f_p(F, 2, 15)], [nl.F, nl.p])
    compare("nonlinear residual p", f_p(F, 2, int(nl.residual_df)), nl.residual_p)
    mask = raw.primary_complete_case.to_numpy()
    values, V = margin_calculation(raw.loc[mask], keys, mask)
    prevalence = pm[pm.kind.eq("prevalence")]
    if list(prevalence.group) != ["reference", "short", "long"]:
        raise ValueError("Marginal group mismatch")
    margin_error = compare("marginal prevalence", values, prevalence.estimate)
    covariance_error = compare("marginal covariance", V, cov.to_numpy())
    se = np.sqrt(np.diag(V))
    compare("marginal SE", se, prevalence.se)
    q = critical(15)
    logit = np.log(values/(1-values))
    radius = q*se/(values*(1-values))
    compare("marginal CI", np.column_stack((
        1/(1+np.exp(-(logit-radius))), 1/(1+np.exp(-(logit+radius))),
    )), prevalence[["lower", "upper"]])
    L = np.array([[-1, 1, 0], [-1, 0, 1]])
    differences = pm[pm.kind.eq("difference")]
    compare("marginal differences", L@values, differences.estimate)
    ds = np.sqrt(np.diag(L@V@L.T))
    dp = L@values
    compare("marginal difference SE", ds, differences.se)
    compare("marginal difference CI", np.column_stack((dp-q*ds, dp+q*ds)),
            differences[["lower", "upper"]])
    compare("marginal difference p", [t_p(v/s, 15) for v,s in zip(dp,ds,strict=True)],
            differences.p)
    return {"status": "pass", "variants": len(VARIANTS), "contrasts": len(rows),
            "max_abs_log_or_error": max(errors), "max_abs_se_error": max(se_errors),
            "max_abs_inference_error": max(inference_errors),
            "max_abs_wald_error": max(wald_errors), "baseline_max_error": baseline_error,
            "nonlinear_max_error": nonlinear_error, "margin_max_abs_error": margin_error,
            "margin_covariance_max_error": covariance_error}


def forest(rows):
    lo = min(.5, rows.lower.min()*.9)
    hi = max(2., rows.upper.max()*1.1)

    def x(v):
        return 250+450*(math.log(v)-math.log(lo))/(math.log(hi)-math.log(lo))

    h = 100+30*len(VARIANTS)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{h}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="Arial,sans-serif" fill="#172b42">',
             '<text x="20" y="26" font-size="21">Sensitivity analysis: survey logistic ORs</text>',
             '<text x="20" y="47" font-size="12">Blue: short; orange: long. '
             '95% design-df CI.</text>',
             f'<path d="M{x(1):.2f} 59 V{h-35}" stroke="#888" stroke-dasharray="4 4"/>']
    for i, name in enumerate(VARIANTS):
        y = 69+30*i
        parts.append(f'<text x="20" y="{y+4}" font-size="12">{html.escape(name)}</text>')
        for r in rows[rows.variant.eq(name)].to_dict("records"):
            color = "#286b82" if r["group"]=="short" else "#b65c36"
            yy = y-5 if r["group"]=="short" else y+5
            parts.extend([
                f'<path d="M{x(r["lower"]):.2f} {yy} H{x(r["upper"]):.2f}" stroke="{color}"/>',
                f'<circle cx="{x(r["or"]):.2f}" cy="{yy}" r="3" fill="{color}"/>',
            ])
    for tick in (.5, .75, 1, 1.5, 2, 3):
        if lo<=tick<=hi:
            parts.append(f'<text x="{x(tick):.2f}" y="{h-15}" text-anchor="middle" '
                         f'font-size="12">{tick:g}</text>')
    return "\n".join([*parts, "</g>", "</svg>"])+"\n"


def margin_figure(pm):
    """Fixed 0–100% scale with 95% pointwise intervals."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="320">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="Arial,sans-serif" fill="#172b42">',
             '<text x="20" y="30" font-size="21">M2 adjusted prevalence</text>',
             '<text x="20" y="51" font-size="12">Survey-weighted predictive margins, 95% CI</text>']
    for tick in range(0, 101, 20):
        x = 170+5.2*tick
        parts.extend([f'<path d="M{x} 68 V250" stroke="#dbe4eb"/>',
                      f'<text x="{x}" y="270" text-anchor="middle" font-size="12">{tick}%</text>'])
    for i, r in enumerate(pm[pm.kind.eq("prevalence")].itertuples(index=False)):
        y = 100+60*i
        x, lo, hi = (170+520*v for v in (r.estimate, r.lower, r.upper))
        parts.extend([
            f'<text x="20" y="{y+4}" font-size="14">{html.escape(r.group)}</text>',
            f'<path d="M{lo:.2f} {y} H{hi:.2f}" stroke="#286b82" stroke-width="2"/>',
            f'<circle cx="{x:.2f}" cy="{y}" r="5" fill="#286b82"/>',
            f'<text x="{x:.2f}" y="{y-11}" text-anchor="middle" font-size="12">'
            f'{100*r.estimate:.1f}%</text>',
        ])
    parts.append('<text x="20" y="302" font-size="12">Standardized to M2 complete cases.</text>')
    return "\n".join([*parts, "</g>", "</svg>"])+"\n"


def report(out, checks):
    rows = pd.read_csv(out/"sensitivity.csv")
    pm = pd.read_csv(out/"margins.csv")
    nl = pd.read_csv(out/"nonlinearity.csv").iloc[0]
    lines = ["# Phase 8 — sensitivity and standardized prevalence", "",
             "Exploratory analyses; no multiplicity correction or causal interpretation.",
             "", "| Variant | N | Contrast | OR (95% CI) | p |",
             "| --- | ---: | --- | --- | ---: |"]
    for r in rows.to_dict("records"):
        lines.append(f"| {r['variant']} | {r['n']} | {r['group']} | "
                     f"{r['or']:.3f} ({r['lower']:.3f}–{r['upper']:.3f}) | {r['p']:.4g} |")
    lines += ["", "## Nonlinearity", "",
              f"Wald F({int(nl.numerator_df)}, {int(nl.design_df)}) = {nl.F:.5f}; p={nl.p:.5g}.",
              "Tests only the two nonlinear terms, not the overall sleep effect.",
              "", "## M2 predictive margins", "",
              "Standardized to the weighted M2 complete-case covariate distribution.",
              "Differences are percentage points versus reference, not causal effects.",
              "", "| Kind | Sleep | Estimate (% or pp) | 95% CI |",
              "| --- | --- | ---: | --- |"]
    for r in pm.itertuples(index=False):
        lines.append(f"| {r.kind} | {r.group} | {100*r.estimate:.2f} | "
                     f"{100*r.lower:.2f}–{100*r.upper:.2f} |")
    lines += ["", "## Interpretation limits", "",
              "M3 has zero residual df; exploratory design-df inference only.",
              "Available-case comparison is not imputation or a missing-not-at-random correction.",
              "Margins are model-based and standardized within selected complete cases.",
              "", "## Independent checks", ""]
    lines += [f"- {k}: {v}" for k, v in checks.items()]
    _atomic_write(out/"report.md", ("\n".join(lines)+"\n").encode())
    _atomic_write(out/"forest.svg", forest(rows).encode())
    _atomic_write(out/"margins.svg", margin_figure(pm).encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/processed/cohort.csv"))
    parser.add_argument("--out", type=Path, default=Path("results/sensitivity"))
    args = parser.parse_args()
    raw = load_cohort(args.input, Path("docs/evidence/phase4_cohort.json"))
    args.out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["Rscript", "analysis/survey_sensitivity.R", str(args.input),
                    str(args.out)], check=True)
    checks = audit(raw, args.out)
    _atomic_write(args.out/"verification.json", _json_bytes(checks))
    report(args.out, checks)
    print(checks)


if __name__ == "__main__":
    main()
