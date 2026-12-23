"""Read-only exploration of the verified Phase 9 aggregate snapshot."""

import hashlib
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from nhanes_sleep.reporting import load

PAGES = (
    "Overview",
    "Descriptive statistics",
    "Regression",
    "Continuous sleep",
    "Sensitivity analyses",
    "Adjusted prevalence",
    "Provenance and methods",
)
MODELS = ("M0", "M1", "M2", "M2_extended", "M3")
GROUPS = ("short", "reference", "long")
GROUP_LABEL = {"short": "Short (<7 h)", "reference": "Reference (7–9 h)", "long": "Long (>9 h)"}
COLORS = ["#17677a", "#b86135"]
MODEL_INFO = {
    "M0": "Unadjusted; primary complete cases.",
    "M1": "Age and sex; primary complete cases.",
    "M2": "Primary: age, sex, education, income ratio and race/Hispanic origin.",
    "M2_extended": "M2 adjustment on the extended complete-case domain.",
    "M3": "Extended adjustment with BMI and smoking; zero residual degrees of freedom.",
    "M4": "Exploratory natural cubic spline, adjusted as in M2; uncensored sleep only.",
}


def load_snapshot(root):
    """Fail closed on changed evidence, including the report itself."""
    data, hashes = load(root)
    manifest = json.loads((root / "phase9/report_manifest.json").read_text(encoding="utf-8"))
    report = (root / "phase9/report.html").read_bytes()
    if manifest.get("mode") != "published" or manifest.get("inputs") != hashes:
        raise ValueError("Aggregate snapshot differs from the verified report manifest")
    if manifest.get("report_sha256") != hashlib.sha256(report).hexdigest():
        raise ValueError("Report digest mismatch")
    return data, hashes, report, manifest


def sleep_contrasts(coef):
    rows = coef[coef.term.str.startswith("sleep_weekday_category")].copy()
    rows["group"] = rows.term.str.removeprefix("sleep_weekday_category")
    return rows


def contrast_frame(rows, name, residual=False):
    """Do not substitute design-df intervals for unavailable residual inference."""
    frame = rows.copy()
    if residual:
        for column in ("lower", "upper", "p"):
            frame[column] = frame["residual_" + column]
    frame["label"] = frame[name].astype(str) + " / " + frame.group.astype(str)
    frame["estimable"] = frame[["or", "lower", "upper", "p"]].notna().all(axis=1)
    return frame


def forest_chart(frame):
    plot = frame.loc[frame.estimable].copy()
    if plot.empty:
        raise ValueError("No estimable contrasts")
    if (plot[["or", "lower", "upper"]] <= 0).any().any():
        raise ValueError("Odds ratio scale must be positive")
    domain = [min(.9, float(plot.lower.min())*.9), max(1.1, float(plot.upper.max())*1.1)]
    scale = alt.Scale(type="log", domain=domain)
    y = alt.Y("label:N", sort=list(plot.label), title=None)
    color = alt.Color("group:N", title="Sleep", scale=alt.Scale(
        domain=["short", "long"], range=COLORS))
    base = alt.Chart(plot).encode(y=y, color=color)
    interval = base.mark_rule(strokeWidth=2).encode(
        x=alt.X("lower:Q", scale=scale, title="Odds ratio (log scale)"), x2="upper:Q")
    point = base.mark_point(filled=True, size=75).encode(
        x=alt.X("or:Q", scale=scale, title="Odds ratio (log scale)"),
        tooltip=[alt.Tooltip("label:N", title="Contrast"),
                 alt.Tooltip("or:Q", format=".4f"), alt.Tooltip("lower:Q", format=".4f"),
                 alt.Tooltip("upper:Q", format=".4f"), alt.Tooltip("p:Q", format=".4g"),
                 alt.Tooltip("n:Q", format=",")])
    reference = alt.Chart(pd.DataFrame({"reference": [1.]})).mark_rule(
        color="#738396", strokeDash=[4, 4]).encode(x=alt.X("reference:Q", scale=scale))
    return (reference+interval+point).properties(height=max(170, 27*len(plot)))


def prevalence_chart(rows):
    frame = rows.copy()
    frame["sleep"] = frame.group.map(GROUP_LABEL)
    for field in ("estimate", "lower", "upper"):
        frame[field] = frame[field]*100
    order = [GROUP_LABEL[g] for g in GROUPS]
    base = alt.Chart(frame).encode(y=alt.Y("sleep:N", sort=order, title=None))
    scale = alt.Scale(domain=[0, 100])
    lines = base.mark_rule(strokeWidth=3, color=COLORS[0]).encode(
        x=alt.X("lower:Q", scale=scale, title="Prevalence (%)"), x2="upper:Q")
    points = base.mark_point(filled=True, size=100, color=COLORS[0]).encode(
        x=alt.X("estimate:Q", scale=scale, title="Prevalence (%)"),
        tooltip=[alt.Tooltip("sleep:N"), alt.Tooltip("estimate:Q", format=".2f"),
                 alt.Tooltip("lower:Q", format=".2f"), alt.Tooltip("upper:Q", format=".2f"),
                 alt.Tooltip("n:Q", format=",")])
    return (lines+points).properties(height=180)


def spline_chart(frame):
    base = alt.Chart(frame).encode(x=alt.X("hours:Q", title="Weekday sleep (hours)",
                                           scale=alt.Scale(zero=False)))
    band = base.mark_area(opacity=.16, color=COLORS[0]).encode(
        y=alt.Y("lower:Q", title="Odds ratio vs 8 h", scale=alt.Scale(zero=False)), y2="upper:Q")
    line = base.mark_line(color=COLORS[0], strokeWidth=2.5).encode(
        y=alt.Y("or:Q", title="Odds ratio vs 8 h", scale=alt.Scale(zero=False)))
    points = base.mark_point(filled=True, size=32, color=COLORS[0]).encode(
        y="or:Q", tooltip=[alt.Tooltip("hours:Q"), alt.Tooltip("or:Q", format=".3f"),
                           alt.Tooltip("lower:Q", format=".3f"),
                           alt.Tooltip("upper:Q", format=".3f"),
                           alt.Tooltip("observed_n:Q", title="Exact observed count")])
    ref = alt.Chart(pd.DataFrame({"reference": [1.]})).mark_rule(
        color="#738396", strokeDash=[4, 4]).encode(y="reference:Q")
    return (band+ref+line+points).properties(height=350)


def show_table(frame, filename, key):
    # Display rounding does not change the full-precision aggregate CSV download.
    st.dataframe(frame.round(6), hide_index=True, width="stretch")
    st.download_button("Download aggregate CSV", frame.to_csv(index=False).encode("utf-8"),
                       file_name=filename, mime="text/csv", key=key)


def overview(d):
    st.header("Study overview")
    domains = d["cohort"]["domains"]
    prev = d["desc"].query("section == 'prevalence' and group == 'overall'").iloc[0]
    a, b, c, e = st.columns(4)
    a.metric("Primary cohort", f"{domains['primary_complete_case']['n']:,}")
    b.metric("Hypertension prevalence", f"{prev.estimate*100:.2f}%")
    c.metric("Survey design df", str(d["audit"]["design_df"]))
    e.metric("Numerical audit", d["audit"]["status"].upper())
    st.info("No significant adjusted weekday sleep association was detected in M2. "
            "This is not evidence of equivalence or absence of an effect.")
    st.subheader("Cohort flow")
    flow = pd.DataFrame(d["cohort"]["primary_flow"])
    flow["step"] = flow.step.str.replace("_", " ")
    flow["order"] = range(len(flow))
    chart = alt.Chart(flow).mark_bar(color=COLORS[0], cornerRadiusEnd=3).encode(
        x=alt.X("remaining:Q", title="Unweighted respondents"),
        y=alt.Y("step:N", sort=list(flow.step), title=None),
        tooltip=["step:N", "remaining:Q", "excluded:Q"]).properties(height=270)
    st.altair_chart(chart, width="stretch")
    show_table(flow.drop(columns="order"), "cohort_flow.csv", "flow_download")
    st.caption("Design built from all positive-weight eligible records before domain selection.")
    st.subheader("Study design")
    st.markdown("Cross-sectional NHANES 2017–2018, adults aged 20 or older. "
                "Primary outcome: mean SBP ≥130 mmHg or DBP ≥80 mmHg or current medication. "
                "Primary exposure: usual weekday/workday sleep interval.")


def descriptive(d):
    st.header("Descriptive statistics")
    desc = d["desc"]
    prev = desc[desc.section.eq("prevalence") & desc.group.isin(GROUPS)]
    st.subheader("Weighted hypertension prevalence")
    st.altair_chart(prevalence_chart(prev[prev.flag.eq("ok")]), width="stretch")
    show_table(prev, "prevalence.csv", "prev_download")
    st.caption("Pointwise 95% confidence intervals; unweighted N and case counts in table.")
    st.subheader("Table 1 · weighted characteristics")
    rows = desc[desc.section.eq("table1")]
    group = st.selectbox("Population", ["overall", *GROUPS], key="descriptive_group")
    variables = list(rows.variable.unique())
    chosen = st.multiselect("Characteristics", variables, default=variables, key="characteristics")
    selected = rows[rows.group.eq(group) & rows.variable.isin(chosen)].copy()
    # Do not expose suppressed numeric cells even if a future snapshot includes them.
    selected.loc[~selected.flag.eq("ok"), ["estimate", "se", "lower", "upper"]] = float("nan")
    st.caption("Estimates are proportions (0–1) or means; counts and missingness are unweighted.")
    show_table(selected, "table1_filtered.csv", "table1_download")
    st.subheader("Official prevalence benchmark")
    bench = desc[desc.section.eq("benchmark")].copy()
    bench["cdc_percent"] = bench.group.map({"crude": 48.2, "age_standardized": 45.4})
    show_table(bench, "benchmark.csv", "benchmark_download")
    st.caption("Separate age ≥18 domain; approximate same-cycle comparison, not replication.")


def inference_mode(key):
    return st.radio("Inference degrees of freedom", ["Design (15)", "Residual"],
                    horizontal=True, key=key) == "Residual"


def display_contrasts(frame, name, key, filename):
    if frame.empty:
        st.info("Select at least one model or variant.")
        return
    if not frame.estimable.all():
        st.warning("Some contrasts are not estimable with the selected inference convention. "
                   "They are omitted from the plot, not replaced with design-df intervals.")
    if frame.estimable.any():
        st.altair_chart(forest_chart(frame), width="stretch")
    columns = [name, "group", "n", "events", "or", "lower", "upper", "p", "estimable"]
    show_table(frame[columns], filename, key)


def regression(d):
    st.header("Survey-weighted regression")
    st.caption("Prevalence odds ratios, not risk ratios; 7–9 hours is the reference.")
    chosen = st.multiselect("Models", MODELS, default=list(MODELS), key="models")
    residual = inference_mode("regression_df")
    frame = sleep_contrasts(d["coef"])
    frame = contrast_frame(frame[frame.model.isin(chosen)], "model", residual)
    display_contrasts(frame, "model", "regression_download", "sleep_contrasts.csv")
    if "M3" in chosen:
        st.warning(MODEL_INFO["M3"] + " Design-df inference is exploratory.")
    if chosen:
        st.markdown("\n".join(f"- **{m}:** {MODEL_INFO[m]}" for m in chosen))
        st.subheader("Global Wald tests and diagnostics")
        show_table(d["joint"][d["joint"].model.isin(chosen)], "wald.csv", "wald_download")
        show_table(d["diagnostics"][d["diagnostics"].model.isin(chosen)],
                   "model_diagnostics.csv", "model_diagnostics_download")
    with st.expander("Full coefficient table"):
        show_table(d["coef"][d["coef"].model.isin(chosen)],
                   "coefficients.csv", "coefficient_download")


def continuous(d):
    st.header("Continuous sleep · natural spline")
    st.caption(MODEL_INFO["M4"] + " Reference 8 h; design-df pointwise intervals.")
    curve = d["spline_data"]
    hours = st.slider("Displayed sleep range (hours)", float(curve.hours.min()),
                      float(curve.hours.max()), (float(curve.hours.min()),
                                                float(curve.hours.max())),
                      step=.25, key="sleep_range")
    subset = curve[curve.hours.between(*hours)]
    st.altair_chart(spline_chart(subset), width="stretch")
    st.altair_chart(alt.Chart(subset).mark_bar(color="#738396").encode(
        x=alt.X("hours:Q", title="Hours", scale=alt.Scale(zero=False)),
        y=alt.Y("observed_n:Q", title="Exact observed count"),
        tooltip=["hours:Q", "observed_n:Q"]).properties(height=150), width="stretch")
    nl = d["nonlinear"].iloc[0]
    a, b = st.columns(2)
    a.metric("Nonlinear Wald p", f"{nl.p:.4f}")
    b.metric("Residual-df p", f"{nl.residual_p:.4f}")
    st.warning("Spline tails are sparse; intervals are not simultaneous. The nonlinear test "
               "does not establish linearity when nonsignificant.")
    show_table(subset, "spline_filtered.csv", "spline_download")


def sensitivity(d):
    st.header("Sensitivity analyses")
    st.warning("Exploratory contrasts, unadjusted for multiplicity. Nominal significance "
               "does not establish robustness or a weekday/weekend interaction.")
    rows = d["sensitivity"]
    variants = list(rows.variant.unique())
    chosen = st.multiselect("Variants", variants, default=variants, key="variants")
    groups = st.multiselect("Sleep contrasts", ["short", "long"],
                            default=["short", "long"], key="sensitivity_groups")
    residual = inference_mode("sensitivity_df")
    subset = rows[rows.variant.isin(chosen) & rows.group.isin(groups)]
    display_contrasts(contrast_frame(subset, "variant", residual), "variant",
                      "sensitivity_download", "sensitivity_filtered.csv")
    st.subheader("Selection due to missing covariates")
    show_table(d["selection"], "selection.csv", "selection_download")
    st.caption("Available-case comparison is not imputation or correction for selection bias.")


def margins(d):
    st.header("Adjusted marginal prevalence")
    rows = d["margins"]
    prev = rows[rows.kind.eq("prevalence")]
    st.altair_chart(prevalence_chart(prev), width="stretch")
    cols = st.columns(3)
    for col, group in zip(cols, GROUPS, strict=True):
        r = prev[prev.group.eq(group)].iloc[0]
        col.metric(GROUP_LABEL[group], f"{r.estimate*100:.2f}%")
    st.caption("Weighted standardization to the M2 complete-case covariate distribution.")
    shown = rows.copy()
    shown[["estimate", "se", "lower", "upper"]] *= 100
    shown["unit"] = shown.kind.map({"prevalence": "%", "difference": "percentage points"})
    show_table(shown, "adjusted_prevalence_percent.csv", "margin_download")
    st.info("Differences are standardized descriptive contrasts, not intervention effects.")


def provenance(d, hashes, report, manifest):
    st.header("Provenance and methods")
    st.success("All 22 aggregate inputs and the HTML report match the published manifest.")
    st.download_button("Download scientific HTML report", report, "nhanes_report.html",
                       "text/html", key="report_download")
    st.download_button("Download report manifest", json.dumps(manifest, indent=2, sort_keys=True),
                       "report_manifest.json", "application/json", key="manifest_download")
    st.subheader("Source files")
    source = pd.DataFrame(d["sources"]["datasets"])[
        ["dataset", "rows", "columns", "bytes", "sha256", "codebook_url"]]
    show_table(source, "source_manifest_aggregate.csv", "source_download")
    st.subheader("Verified aggregate fingerprints")
    show_table(pd.DataFrame(sorted(hashes.items()), columns=["file", "sha256"]),
               "aggregate_hashes.csv", "hash_download")
    st.subheader("Independent numerical audit")
    st.json(d["audit"], expanded=False)
    st.json(d["sens_check"], expanded=False)
    st.subheader("R session")
    st.code(d["session"].decode("utf-8"), language="text")
    st.markdown("Study limitations: cross-sectional design, self-reported sleep, "
                "one blood-pressure examination, residual confounding, missingness and "
                "limited PSU-level information. Not a clinical prediction tool.")
    st.markdown("[NHANES variance estimation]"
                "(https://wwwn.cdc.gov/nchs/nhanes/tutorials/VarianceEstimation.aspx)")


def run(root: Path):
    st.set_page_config(page_title="NHANES Sleep & Hypertension", layout="wide",
                       page_icon="📊")
    st.title("Sleep duration & hypertension")
    st.caption("NHANES 2017–2018 · Research dashboard · Verified aggregate evidence")
    try:
        d, hashes, report, manifest = load_snapshot(root)
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Evidence validation failed: {exc}")
        st.stop()
    st.sidebar.header("Research explorer")
    page = st.sidebar.radio("View", PAGES, key="view")
    st.sidebar.caption("Read-only. Filters select published estimates; they do not refit models.")
    st.sidebar.caption("No participant records, uploads, clinical predictions or live data calls.")
    handlers = {
        PAGES[0]: overview, PAGES[1]: descriptive, PAGES[2]: regression,
        PAGES[3]: continuous, PAGES[4]: sensitivity, PAGES[5]: margins,
    }
    if page == PAGES[6]:
        provenance(d, hashes, report, manifest)
    else:
        handlers[page](d)
