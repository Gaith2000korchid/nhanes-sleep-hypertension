"""Run R survey and independently check Taylor estimates; publish aggregate SVGs."""

import hashlib
import html
import json
import math
import subprocess
from pathlib import Path

import pandas as pd

from nhanes_sleep.ingestion import _atomic_write, _json_bytes

STANDARD_COUNTS = (85671, 72816, 45364)
CDC = {"crude": .482, "age_standardized": .454}


class DescriptiveError(RuntimeError):
    """Descriptive analysis or verification failed."""


def load_cohort(path: Path, reference: Path) -> pd.DataFrame:
    evidence = json.loads(reference.read_text())
    payload = path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != evidence["output"]["sha256"]:
        raise DescriptiveError("Cohort hash differs from Phase 4 evidence")
    raw = pd.read_csv(path, float_precision="round_trip")
    if len(raw) != 9254 or raw["SEQN"].nunique() != 9254:
        raise DescriptiveError("Unexpected cohort dimensions")
    eligible = raw.loc[raw["design_eligible"]].copy()
    if len(eligible) != 8704 or eligible["primary_complete_case"].sum() != 4315:
        raise DescriptiveError("Unexpected design or primary domain")
    return eligible


def taylor_se(raw: pd.DataFrame, influence: pd.Series) -> float:
    """With-replacement stratified PSU variance, including zero domain contributions."""
    totals = raw.assign(_u=influence).groupby(["SDMVSTRA", "SDMVPSU"])["_u"].sum()
    variance = 0.0
    for _, values in totals.groupby(level=0):
        m = len(values)
        if m < 2:
            raise DescriptiveError("Singleton stratum in full design")
        variance += m / (m - 1) * float(((values - values.mean()) ** 2).sum())
    return math.sqrt(variance)


def ratio(raw: pd.DataFrame, mask: pd.Series, values: pd.Series) -> tuple:
    w = raw["WTMEC2YR"]
    take = mask & values.notna()
    denominator = w.loc[take].sum()
    if denominator <= 0:
        raise DescriptiveError("Empty estimate domain")
    p = float((w.loc[take] * values.loc[take]).sum() / denominator)
    u = pd.Series(0.0, index=raw.index)
    u.loc[take] = w.loc[take] * (values.loc[take] - p) / denominator
    return p, taylor_se(raw, u), int(take.sum()), u


def standardized(raw: pd.DataFrame, mask: pd.Series, values: pd.Series) -> tuple:
    groups = (raw["age"].between(18, 39), raw["age"].between(40, 59), raw["age"].ge(60))
    point = 0.0
    influence = pd.Series(0.0, index=raw.index)
    n = 0
    for count, group in zip(STANDARD_COUNTS, groups, strict=True):
        p, _, size, u = ratio(raw, mask & group, values)
        alpha = count / sum(STANDARD_COUNTS)
        point += alpha * p
        influence += alpha * u
        n += size
    return point, taylor_se(raw, influence), n


def _mask(raw: pd.DataFrame, section: str, group: str) -> pd.Series:
    if section == "benchmark":
        mask = raw["benchmark_domain"]
        ages = {"age18_39": raw["age"].between(18, 39),
                "age40_59": raw["age"].between(40, 59), "age60plus": raw["age"].ge(60)}
        return mask & ages[group] if group in ages else mask
    if group == "adults20_available":
        return raw["outcome_domain"]
    if group == "extended":
        return raw["extended_complete_case"]
    mask = raw["primary_complete_case"]
    return mask if group == "overall" else mask & raw["sleep_weekday_category"].eq(group)


def verify(raw: pd.DataFrame, estimates: pd.DataFrame) -> dict:
    checked = 0
    max_point = max_se = 0.0
    if estimates.duplicated(["section", "group", "variable", "level"]).any():
        raise DescriptiveError("Duplicate estimate rows")
    for row in estimates.itertuples(index=False):
        mask = _mask(raw, row.section, row.group)
        x = raw[row.variable]
        if row.kind == "standardized":
            p, se, n = standardized(raw, mask, x)
        else:
            if isinstance(row.level, str) and row.level:
                x = x.eq(row.level).astype(float).where(x.notna() & x.ne("unknown"))
            p, se, n, _ = ratio(raw, mask, x)
        if n != row.n or int(mask.sum()) - n != row.missing:
            raise DescriptiveError("R/Python denominator discrepancy")
        if row.flag != "ok":
            if pd.notna(row.estimate) or pd.notna(row.lower):
                raise DescriptiveError("Flagged estimate not suppressed")
            continue
        dp, ds = abs(p - row.estimate), abs(se - row.se)
        if dp > 1e-8 or ds > 1e-8:
            raise DescriptiveError(
                f"R/Python discrepancy: {row.section}/{row.group}/{row.variable}"
            )
        if not row.lower <= row.estimate <= row.upper:
            raise DescriptiveError("Invalid confidence interval")
        if row.kind != "mean" and not 0 <= row.lower <= row.upper <= 1:
            raise DescriptiveError("Proportion confidence interval outside [0,1]")
        max_point, max_se = max(max_point, dp), max(max_se, ds)
        checked += 1
    if checked == 0:
        raise DescriptiveError("No verified estimates")
    return {"verified_estimates": checked, "suppressed": len(estimates) - checked,
            "max_abs_point_difference": max_point, "max_abs_se_difference": max_se}


def _fmt(value: float, scale: float = 1) -> str:
    return f"{value * scale:.2f}" if pd.notna(value) else "NA"


def render_markdown(estimates: pd.DataFrame, verification: dict) -> str:
    lines = ["# Phase 5 — survey-weighted descriptive analysis", "",
             "NHANES 2017–2018; MEC weights, strata and nested PSUs. "
             "Taylor linearization; 95% t-based logit CIs for proportions.",
             "Complete-case estimates may be affected by selection. No adjusted association.",
             "", "## Table 1: primary cohort, overall and by weekday sleep", "",
             "Means or percentages (95% CI); n is the unweighted available denominator.",
             "", "| Group | Variable | Level | n | Missing | Estimate (95% CI) |",
             "| --- | --- | --- | ---: | ---: | --- |"]
    for row in estimates.itertuples(index=False):
        if row.section != "table1":
            continue
        scale = 100 if row.kind == "proportion" else 1
        val = f"{_fmt(row.estimate, scale)} ({_fmt(row.lower, scale)}, "
        val += f"{_fmt(row.upper, scale)})" if row.flag == "ok" else f"NA; {row.flag})"
        lines.append(f"| {row.group} | {row.variable} | {row.level or ''} | "
                     f"{row.n} | {row.missing} | {val} |")
    lines += ["", "## Hypertension prevalence and CDC comparison", "",
              "| Domain | n | Weighted % | 95% CI | CDC % | Difference (pp) |",
              "| --- | ---: | ---: | --- | ---: | ---: |"]
    for row in estimates.itertuples(index=False):
        if row.section == "table1":
            continue
        cdc = CDC.get(row.group) if row.section == "benchmark" else None
        delta = _fmt(row.estimate - cdc, 100) if cdc is not None else "—"
        published = _fmt(cdc, 100) if cdc is not None else "—"
        lines.append(f"| {row.group} | {row.n} | {_fmt(row.estimate,100)} | "
                     f"{_fmt(row.lower,100)}–{_fmt(row.upper,100)} | {published} | {delta} |")
    lines += ["", "The 18+ benchmark is approximate: first three positive paired readings,",
              "known pregnancy excluded, known medication required; CDC sample N=5,199.",
              "The estimates use the same survey cycle, not independent samples.",
              "Standardized prevalence uses the 2000 projected US population.",
              "", "## Independent Python validation", ""]
    lines += [f"- {k}: {v}" for k, v in verification.items()]
    return "\n".join(lines) + "\n"


def svg_plot(estimates: pd.DataFrame, section: str, groups: tuple[str, ...], title: str) -> str:
    """Deterministic vector plot of weighted estimates with 95% confidence intervals."""
    rows = estimates.loc[estimates["section"].eq(section)].set_index("group")
    height = 145 + 58 * len(groups)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" '
        f'viewBox="0 0 760 {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial, sans-serif" fill="#172b42">',
        f'<text x="24" y="33" font-size="21" font-weight="bold">{html.escape(title)}</text>',
        '<text x="24" y="58" font-size="13">NHANES 2017–2018 | MEC-weighted | 95% CI</text>',
    ]
    for tick in range(0, 101, 20):
        x = 225 + 4.8 * tick
        parts.append(f'<path d="M{x} 79 V{height-65}" stroke="#dbe4eb"/>')
        parts.append(f'<text x="{x}" y="{height-42}" text-anchor="middle" '
                     f'font-size="12">{tick}%</text>')
    for i, group in enumerate(groups):
        r = rows.loc[group]
        y = 105 + i * 58
        label = html.escape(group.replace("_", " "))
        parts.append(f'<text x="24" y="{y+4}" font-size="14">{label} (n={r.n})</text>')
        if r.flag == "ok":
            a, b, p = (225 + 480 * r[k] for k in ("lower", "upper", "estimate"))
            parts += [
                f'<path d="M{a:.2f} {y} H{b:.2f} M{a:.2f} {y-5} v10 '
                f'M{b:.2f} {y-5} v10" stroke="#286b82" stroke-width="2"/>',
                f'<circle cx="{p:.2f}" cy="{y}" r="5" fill="#286b82"/>',
                f'<text x="{p:.2f}" y="{y-11}" text-anchor="middle" font-size="12">'
                f'{100*r.estimate:.1f}%</text>',
            ]
        if section == "benchmark" and group in CDC:
            x = 225 + 480 * CDC[group]
            parts.append(f'<path d="M{x:.2f} {y-9} v18" stroke="#b65c36" stroke-width="2"/>')
    parts.append('<text x="24" y="' + str(height-13) + '" font-size="12">'
                 + ("Orange marker: CDC published value." if section == "benchmark"
                    else "Unadjusted descriptive estimates; not causal effects.") + '</text>')
    return "\n".join([*parts, "</g>", "</svg>"]) + "\n"


def run_descriptive(path: Path, reference: Path, out: Path, script: Path) -> dict:
    raw = load_cohort(path, reference)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["Rscript", str(script), str(path), str(out)], check=True)
    estimates = pd.read_csv(out / "estimates.csv", keep_default_na=False, na_values=[""])
    estimates["level"] = estimates["level"].fillna("")
    checks = verify(raw, estimates)
    _atomic_write(out / "verification.json", _json_bytes(checks))
    _atomic_write(out / "report.md", render_markdown(estimates, checks).encode())
    _atomic_write(out / "prevalence.svg", svg_plot(
        estimates, "prevalence", ("short", "reference", "long"),
        "Hypertension prevalence by weekday sleep").encode())
    _atomic_write(out / "benchmark.svg", svg_plot(
        estimates, "benchmark", ("crude", "age_standardized"),
        "Comparison with NCHS Data Brief 364").encode())
    return checks
