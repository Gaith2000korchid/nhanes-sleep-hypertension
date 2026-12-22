"""Orchestrate survey regressions, independently check categorical coefficients."""

import html
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from nhanes_sleep.descriptive import load_cohort
from nhanes_sleep.ingestion import _atomic_write, _json_bytes

DOMAINS = {"M0": 4315, "M1": 4315, "M2": 4315, "M2_extended": 4262,
           "M3": 4262, "M4": 4285}
LEVELS = {
    "sleep_weekday_category": ("short", "long"),
    "sex": ("female",),
    "education": ("high_school_or_below", "some_college"),
    "race": ("mexican_american", "other_hispanic", "non_hispanic_black",
             "non_hispanic_asian", "other_multiracial"),
    "smoking": ("former", "current"),
}


class RegressionError(RuntimeError):
    """Regression output failed validation."""


def matrix(raw: pd.DataFrame, model: str) -> pd.DataFrame:
    fields = ["sleep_weekday_category"]
    if model != "M0":
        fields += ["age", "sex"]
    if model not in ("M0", "M1"):
        fields += ["education", "income_ratio", "race"]
    if model == "M3":
        fields += ["bmi", "smoking"]
    x = pd.DataFrame({"(Intercept)": 1.0}, index=raw.index)
    for field in fields:
        if field in LEVELS:
            for level in LEVELS[field]:
                x[field + level] = raw[field].eq(level).astype(float)
        else:
            x[field] = raw[field].astype(float)
    return x


def irls(x: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Independent weighted logistic point estimates; no naive standard errors."""
    w = w / w.mean()
    b = np.zeros(x.shape[1])
    for _ in range(100):
        mu = 1 / (1 + np.exp(-np.clip(x @ b, -700, 700)))
        h = x.T @ ((w * mu * (1-mu))[:, None] * x)
        delta = np.linalg.solve(h, x.T @ (w * (y-mu)))
        b += delta
        if np.max(np.abs(delta)) < 1e-10:
            return b
    raise RegressionError("Independent IRLS did not converge")


def validate(raw: pd.DataFrame, c: pd.DataFrame, d: pd.DataFrame,
             j: pd.DataFrame, s: pd.DataFrame) -> dict:
    if set(c.model) != set(DOMAINS) or set(d.model) != set(DOMAINS):
        raise RegressionError("Unexpected model set")
    if c.duplicated(["model", "term"]).any() or d.model.duplicated().any():
        raise RegressionError("Duplicate coefficients or diagnostics")
    if not np.isfinite(c[["log_or", "se", "or", "lower", "upper", "p"]]).all().all():
        raise RegressionError("Nonfinite coefficient inference")
    if not ((c.lower <= c["or"]) & (c["or"] <= c.upper) & c.p.between(0, 1)).all():
        raise RegressionError("Invalid inference")
    if not np.allclose(np.exp(c.log_or), c["or"], rtol=1e-10):
        raise RegressionError("OR transformation mismatch")
    max_delta = 0.0
    count = 0
    for model, n in DOMAINS.items():
        diag = d.loc[d.model.eq(model)].iloc[0]
        rows = c.loc[c.model.eq(model)].set_index("term")
        if diag.n != n or not rows.n.eq(n).all() or diag.design_df != 15:
            raise RegressionError("Unexpected model denominator or design df")
        if not diag.converged or diag["rank"] != len(rows):
            raise RegressionError("Nonconverged or rank-deficient model")
        if model == "M4":
            continue
        domain = "extended_complete_case" if model in ("M2_extended", "M3") else (
            "primary_complete_case"
        )
        sample = raw.loc[raw[domain]]
        x = matrix(sample, model)
        y = sample.hypertension_130_80.to_numpy()
        if int(y.sum()) != diag.events or set(x.columns) != set(rows.index):
            raise RegressionError("Independent model matrix mismatch")
        b = irls(x.to_numpy(), y, sample.WTMEC2YR.to_numpy())
        error = float(np.max(np.abs(b - rows.loc[x.columns, "log_or"].to_numpy())))
        if error > 1e-6:
            raise RegressionError("Independent IRLS coefficient mismatch")
        max_delta = max(max_delta, error)
        count += len(b)
    if set(j.model) != set(DOMAINS) or not j.p.between(0, 1).all():
        raise RegressionError("Missing or invalid global Wald tests")
    ref = s.loc[s.hours.eq(8)]
    if len(ref) != 1 or ref.iloc[0]["or"] != 1 or ref.iloc[0].se != 0:
        raise RegressionError("Spline reference contrast mismatch")
    if not ((s.lower <= s["or"]) & (s["or"] <= s.upper)).all():
        raise RegressionError("Invalid spline interval")
    return {"categorical_coefficients_checked": count, "max_abs_log_or_difference": max_delta,
            "models": len(DOMAINS), "spline_grid_points": len(s),
            "spline_reference_hours": 8, "covariance_validation": "Phase 7 pending"}


def forest(c: pd.DataFrame) -> str:
    rows = c[c.term.str.startswith("sleep_weekday_category")]
    width, height = 800, 104 + 34 * len(rows)
    low = min(.5, float(rows.lower.min())*.9)
    high = max(2, float(rows.upper.max())*1.1)

    def pos(v):
        return 270 + 490*(math.log(v)-math.log(low))/(math.log(high)-math.log(low))

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="Arial,sans-serif" fill="#172b42">',
             '<text x="20" y="28" font-size="21" font-weight="bold">Survey logistic models</text>',
             '<text x="20" y="49" font-size="13">Prevalence odds ratios | 95% pointwise CI</text>',
             f'<path d="M{pos(1):.2f} 65 V{height-38}" stroke="#999" stroke-dasharray="4 4"/>']
    for i, (_, r) in enumerate(rows.iterrows()):
        y = 81 + i*34
        group = r.term.replace("sleep_weekday_category", "")
        label = f"{r.model} {group}: {r['or']:.2f} [{r.lower:.2f}, {r.upper:.2f}]"
        parts += [f'<text x="20" y="{y+4}" font-size="12">{html.escape(label)}</text>',
                  f'<path d="M{pos(r.lower):.2f} {y} H{pos(r.upper):.2f}" '
                  'stroke="#286b82" stroke-width="2"/>',
                  f'<circle cx="{pos(r["or"]):.2f}" cy="{y}" r="4" fill="#286b82"/>']
    for tick in (.25, .5, 1, 2, 4, 8):
        if low <= tick <= high:
            parts.append(f'<text x="{pos(tick):.2f}" y="{height-18}" '
                         f'text-anchor="middle" font-size="12">{tick:g}</text>')
    return "\n".join([*parts, "</g>", "</svg>"]) + "\n"


def spline_plot(s: pd.DataFrame) -> str:
    lo, hi = math.log(float(s.lower.min())), math.log(float(s.upper.max()))
    lo, hi = min(lo, -.1), max(hi, .1)

    def x(v):
        return 70 + 650*(v-s.hours.min())/(s.hours.max()-s.hours.min())

    def y(v):
        return 340 - 265*(math.log(v)-lo)/(hi-lo)

    def points(field, frame):
        return " ".join(f"{x(r.hours):.2f},{y(getattr(r, field)):.2f}"
                        for r in frame.itertuples(index=False))

    center = " ".join(f"{x(r.hours):.2f},{y(r['or']):.2f}" for _, r in s.iterrows())
    band = points("lower", s) + " " + points("upper", s.iloc[::-1])
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="400">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="Arial,sans-serif" fill="#172b42">',
             '<text x="20" y="27" font-size="20" font-weight="bold">M4 natural spline</text>',
             '<text x="20" y="48" font-size="13">Adjusted odds ratio vs 8 h; '
             'pointwise 95% CI</text>',
             f'<path d="M70 {y(1):.2f} H720" stroke="#999" stroke-dasharray="4 4"/>',
             f'<polygon points="{band}" fill="#b9dbe5" opacity=".8"/>',
             f'<polyline points="{center}" fill="none" stroke="#286b82" stroke-width="2.5"/>']
    for tick in range(3, 14):
        parts.append(f'<text x="{x(tick):.2f}" y="363" text-anchor="middle" '
                     f'font-size="12">{tick}</text>')
    for tick in (.125, .25, .5, 1, 2, 4, 8, 16):
        if lo <= math.log(tick) <= hi:
            parts.append(f'<text x="60" y="{y(tick)+4:.2f}" text-anchor="end" '
                         f'font-size="12">{tick:g}</text>')
    parts.append('<text x="395" y="387" text-anchor="middle" font-size="13">Hours</text>')
    return "\n".join([*parts, "</g>", "</svg>"]) + "\n"


def run_regression(path: Path, reference: Path, out: Path, script: Path) -> dict:
    raw = load_cohort(path, reference)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["Rscript", str(script), str(path), str(out)], check=True)
    c, d, j, s = (pd.read_csv(out / f"{n}.csv") for n in
                  ("coefficients", "diagnostics", "joint", "spline"))
    checks = validate(raw, c, d, j, s)
    _atomic_write(out / "verification.json", _json_bytes(checks))
    _atomic_write(out / "forest.svg", forest(c).encode())
    _atomic_write(out / "spline.svg", spline_plot(s).encode())
    lines = ["# Phase 6 — survey-weighted logistic regression", "",
             "Prevalence odds ratios; not risk ratios or causal effects.",
             "Design df=15; residual-df inference is also reported when positive.",
             "M2 is primary; M3/M4 exploratory; pointwise intervals, no multiplicity correction.",
             "", "| Model | Contrast | N | OR | 95% CI | p | Residual-df p |",
             "| --- | --- | ---: | ---: | --- | ---: | ---: |"]
    for r in c[c.term.str.startswith("sleep_weekday_category")].itertuples(index=False):
        # Avoid namedtuple renaming of Python keyword 'or'.
        row = c.loc[c.model.eq(r.model) & c.term.eq(r.term)].iloc[0]
        odds = row["or"]
        rp = f"{r.residual_p:.4g}" if pd.notna(r.residual_p) else "NA"
        lines.append(f"| {r.model} | {r.term.replace('sleep_weekday_category','')} | "
                     f"{r.n} | {odds:.3f} | {r.lower:.3f}–{r.upper:.3f} | {r.p:.4g} | {rp} |")
    lines += ["", "## Diagnostics", "",
              "See diagnostics.csv for convergence, ranks, degrees of freedom and warnings.",
              "Low residual degrees of freedom limit inference; M3 may have no residual df.",
              "Spline is an adjusted conditional OR contrast against 8 h, not adjusted prevalence.",
              "No formal nonlinear-versus-linear test or standardized prevalence in this phase.",
              "Formal independent covariance validation is reserved for Phase 7.", ""]
    lines += [f"- {k}: {v}" for k, v in checks.items()]
    _atomic_write(out / "report.md", ("\n".join(lines)+"\n").encode())
    return checks
