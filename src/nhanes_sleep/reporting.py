"""Deterministic, standalone scientific report from audited aggregate results."""

import argparse
import base64
import hashlib
import html
import json
from pathlib import Path

import pandas as pd

from nhanes_sleep.ingestion import _atomic_write, _json_bytes

INPUTS = {
    "sources": ("nhanes_2017_2018_manifest.json", "qc/source_manifest.json"),
    "quality": ("phase3_data_quality.json", "qc/data_quality.json"),
    "cohort": ("phase4_cohort.json", "qc/cohort.json"),
    "desc": ("phase5/estimates.csv", "descriptive/estimates.csv"),
    "desc_check": ("phase5/verification.json", "descriptive/verification.json"),
    "prevalence": ("phase5/prevalence.svg", "descriptive/prevalence.svg"),
    "benchmark": ("phase5/benchmark.svg", "descriptive/benchmark.svg"),
    "coef": ("phase6/coefficients.csv", "regression/coefficients.csv"),
    "diagnostics": ("phase6/diagnostics.csv", "regression/diagnostics.csv"),
    "joint": ("phase6/joint.csv", "regression/joint.csv"),
    "spline_data": ("phase6/spline.csv", "regression/spline.csv"),
    "forest": ("phase6/forest.svg", "regression/forest.svg"),
    "spline": ("phase6/spline.svg", "regression/spline.svg"),
    "session": ("phase6/r_session.txt", "regression/r_session.txt"),
    "audit": ("phase7/audit.json", "statistical_audit/audit.json"),
    "sensitivity": ("phase8/sensitivity.csv", "sensitivity/sensitivity.csv"),
    "nonlinear": ("phase8/nonlinearity.csv", "sensitivity/nonlinearity.csv"),
    "margins": ("phase8/margins.csv", "sensitivity/margins.csv"),
    "selection": ("phase8/selection.csv", "sensitivity/selection.csv"),
    "sens_check": ("phase8/verification.json", "sensitivity/verification.json"),
    "sens_forest": ("phase8/forest.svg", "sensitivity/forest.svg"),
    "margin_fig": ("phase8/margins.svg", "sensitivity/margins.svg"),
}
TITLES = {
    "abstract": "Abstract", "background": "Background", "methods": "Methods",
    "cohort": "Cohort and data quality", "descriptive": "Descriptive results",
    "regression": "Regression", "sensitivity": "Sensitivity analyses",
    "margins": "Adjusted prevalence", "validation": "Numerical validation",
    "discussion": "Discussion and limitations", "references": "References",
    "provenance": "Reproducibility and provenance",
}
CSS = """
*{box-sizing:border-box}body{margin:0;background:#f0f4f6;color:#172b42;
font:16px/1.65 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1180px;margin:auto;background:white;padding:clamp(20px,5vw,60px)}
header{border-top:7px solid #17677a;padding-top:24px;margin-bottom:28px}
.kicker{font-size:.82rem;letter-spacing:.1em;text-transform:uppercase;color:#17677a}
h1{font-size:clamp(2rem,4vw,3rem);line-height:1.13;margin:.5em 0}
h2{font-size:1.6rem;border-bottom:1px solid #dce5eb;padding-bottom:8px;margin-top:45px}
h3{font-size:1.15rem;margin-top:26px}a{color:#075b79;text-underline-offset:3px}
nav{display:flex;flex-wrap:wrap;gap:8px 20px;padding:16px 0;border-block:1px solid #dce5eb}
.lede{background:#edf5f6;padding:14px 18px;border-left:3px solid #17677a}
.small,figcaption{color:#526376;font-size:.85rem}
.table-wrap{overflow-x:auto;margin:18px 0 24px}table{border-collapse:collapse;width:100%;
font-size:.85rem;font-variant-numeric:tabular-nums}th,td{padding:9px 10px;
border-bottom:1px solid #dce5eb;text-align:left;vertical-align:top}thead{background:#e8eff3}
tbody tr:nth-child(even){background:#f8fafb}caption{text-align:left;font-weight:650;
font-size:1rem;margin-bottom:8px}figure{margin:24px 0}figure img{max-width:100%;
height:auto;display:block;margin:auto;border:1px solid #dce5eb}td,code{overflow-wrap:anywhere}
pre{white-space:pre-wrap}footer{border-top:1px solid #dce5eb;margin-top:40px;padding-top:12px}
@media print{body{background:white}main{max-width:none;padding:0}nav{display:none}
h2,h3{break-after:avoid}figure,tr{break-inside:avoid}thead{display:table-header-group}
.table-wrap{overflow:visible}a{color:inherit}}
"""


def esc(value):
    return html.escape(str(value), quote=True)


def table(caption, headers, rows):
    body = []
    for row in rows:
        if len(row) != len(headers):
            raise ValueError("Table row width mismatch")
        body.append("<tr>"+"".join(f"<td>{esc(v)}</td>" for v in row)+"</tr>")
    head = "".join(f'<th scope="col">{esc(v)}</th>' for v in headers)
    return "\n".join([
        '<div class="table-wrap"><table>', f"<caption>{esc(caption)}</caption>",
        f"<thead><tr>{head}</tr></thead><tbody>", *body, "</tbody></table></div>",
    ])


def fmt(v, digits=2):
    return "Not estimable" if pd.isna(v) else f"{v:.{digits}f}"


def pval(v):
    return "Not estimable" if pd.isna(v) else f"{v:.4g}"


def interval(r, scale=1, digits=2, key="estimate"):
    if any(pd.isna(r[k]) for k in (key, "lower", "upper")):
        return "Not estimable"
    return (f"{r[key]*scale:.{digits}f} "
            f"({r['lower']*scale:.{digits}f}–{r['upper']*scale:.{digits}f})")


def odds(r):
    return interval(r, digits=3, key="or")


def figure(data, alt, caption):
    low = data.lower()
    if not low.startswith(b"<svg ") or any(
        x in low for x in (b"<script", b"<!doctype", b"foreignobject",
                           b"javascript:", b"onload=", b"href=")
    ):
        raise ValueError("Unexpected SVG content")
    encoded = base64.b64encode(data).decode("ascii")
    return (f'<figure><img alt="{esc(alt)}" src="data:image/svg+xml;base64,{encoded}">'
            f"<figcaption>{esc(caption)}</figcaption></figure>")


def load(root, live=False):
    data, hashes = {}, {}
    for key, names in INPUTS.items():
        relative = names[int(live)]
        path = root/relative
        payload = path.read_bytes()
        hashes[relative] = hashlib.sha256(payload).hexdigest()
        if path.suffix == ".json":
            data[key] = json.loads(payload)
        elif path.suffix == ".csv":
            data[key] = pd.read_csv(path, keep_default_na=False, na_values=[""])
        else:
            data[key] = payload
    validate(data)
    return data, hashes


def validate(d):
    primary = d["cohort"]["domains"]["primary_complete_case"]["n"]
    if d["sources"]["cycle"] != "2017-2018" or len(d["sources"]["datasets"]) != 6:
        raise ValueError("Unexpected sources")
    if d["quality"]["merge"]["lost_demographic_rows"] != 0:
        raise ValueError("Demographic spine lost")
    if d["cohort"]["primary_flow"][-1]["remaining"] != primary:
        raise ValueError("Cohort flow mismatch")
    desc, c, s = d["desc"], d["coef"], d["sensitivity"]
    if len(desc) != 91 or d["desc_check"]["verified_estimates"] != 91:
        raise ValueError("Incomplete descriptive evidence")
    if desc.duplicated(["section", "group", "variable", "level"]).any():
        raise ValueError("Duplicate descriptive rows")
    if len(c) != 64 or len(s) != 32:
        raise ValueError("Incomplete regression evidence")
    if d["audit"]["status"] != "pass" or d["audit"]["covariance_cells"] != 824:
        raise ValueError("Statistical audit not passed")
    if d["sens_check"]["status"] != "pass":
        raise ValueError("Sensitivity audit not passed")
    if len(d["spline_data"]) != 43 or len(d["margins"]) != 5:
        raise ValueError("Incomplete spline or margin evidence")
    if not d["margins"].n.eq(primary).all():
        raise ValueError("Margin denominator mismatch")
    for frame, keys in [(c, ["model", "term"]), (s, ["variant", "group"])]:
        if frame.duplicated(keys).any():
            raise ValueError("Duplicate regression rows")
        if not (frame.lower.le(frame["or"]) & frame["or"].le(frame.upper)).all():
            raise ValueError("Invalid odds ratio interval")
    baseline = c[c.model.eq("M2") & c.term.str.startswith("sleep_weekday_category")]
    sens = s[s.variant.eq("primary")]
    if len(baseline) != 2 or len(sens) != 2:
        raise ValueError("Primary contrasts missing")
    for r in baseline.to_dict("records"):
        other = sens[sens.group.eq(r["term"].removeprefix("sleep_weekday_category"))].iloc[0]
        if abs(r["or"]-other["or"])>1e-8 or r["n"]!=primary or other["n"]!=primary:
            raise ValueError("Primary estimates disagree")


def label(v):
    return "" if pd.isna(v) else str(v).replace("_", " ")


def table1(frame):
    rows = frame[frame.section.eq("table1")]
    groups = ["overall", "short", "reference", "long"]
    result = []
    for (variable, level), group in rows.groupby(["variable", "level"], sort=False, dropna=False):
        if set(group.group) != set(groups) or len(group)!=4:
            raise ValueError("Incomplete Table 1 groups")
        item = label(variable) + (": "+label(level) if label(level) else "")
        cells = [item]
        for g in groups:
            r = group[group.group.eq(g)].iloc[0]
            text = interval(r, 100 if r.kind=="proportion" else 1)
            if r.flag != "ok":
                text = f"Suppressed ({r.flag})"
            elif r.kind == "proportion":
                text += " %"
            cells.append(f"{text}; n={r.n:,}; missing={r.missing}")
        result.append(cells)
    return table("Table 1. Weighted participant characteristics",
                 ["Characteristic", "Overall", "Short", "7–9 h", "Long"], result)


def section(key, body):
    return f'<section id="{key}"><h2>{esc(TITLES[key])}</h2>\n{body}\n</section>'


def render(d, hashes, live=False):
    cohort = d["cohort"]
    primary = cohort["domains"]["primary_complete_case"]["n"]
    desc, c = d["desc"], d["coef"]
    overall = desc[desc.section.eq("prevalence") & desc.group.eq("overall")].iloc[0]
    m2 = c[c.model.eq("M2") & c.term.str.startswith("sleep_weekday_category")]
    short, long = [m2[m2.term.str.endswith(g)].iloc[0] for g in ("short", "long")]
    nl = d["nonlinear"].iloc[0]
    mode = "Fresh pipeline results" if live else "Frozen CI-verified aggregate evidence"
    parts = ['<!doctype html>', '<html lang="en"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<title>Sleep duration and hypertension | NHANES 2017–2018</title>',
             '<meta http-equiv="Content-Security-Policy" content="default-src '
             "'none'; img-src data:; style-src 'unsafe-inline'\">",
             "<style>"+CSS+"</style></head><body><main>",
             '<header><div class="kicker">Scientific report · NHANES 2017–2018</div>',
             "<h1>Sleep duration and hypertension in US adults</h1>",
             "<p>Cross-sectional analysis of a complex national health survey</p>",
             f'<p class="small">{esc(mode)} · Protocol v0.2 · Reporting phase 9</p></header>',
             '<nav aria-label="Report contents">'+"".join(
                 f'<a href="#{key}">{esc(title)}</a>' for key,title in TITLES.items())+"</nav>"]
    parts.append(section("abstract", f"""
<p><strong>Objective.</strong> Assess the association between usual weekday sleep duration
and prevalent hypertension in adults aged 20 or older.</p>
<p><strong>Methods.</strong> Survey-weighted descriptive statistics and quasibinomial
regression with Taylor linearization were applied to {primary:,} complete cases.</p>
<p><strong>Results.</strong> Weighted hypertension prevalence was {interval(overall,100)}%.
The primary adjusted ORs were {odds(short)} for short sleep (p={pval(short.p)})
and {odds(long)} for long sleep (p={pval(long.p)}), versus 7–9 hours.
The nonlinear Wald test yielded p={pval(nl.p)}.</p>
<p class="lede"><strong>Conclusion.</strong> No statistically significant weekday sleep
association was detected in the primary model. This does not establish equivalence or
absence of an effect. Secondary weekend results require cautious interpretation.</p>"""))
    parts.append(section("background", """
<p>Sleep duration has been associated with hypertension in observational surveys.
A large US survey analysis [1] and earlier NHANES analyses [2,3] motivate the study
of short and long sleep. Comparisons are complicated by different sleep measures,
blood pressure thresholds, age restrictions and covariate adjustment.</p>
<p>The aim is a transparent and reproducible analysis of a single complete
NHANES cycle, not a novel causal or clinical prediction claim.</p>"""))
    parts.append(section("methods", """
<h3>Population and clinical definitions</h3>
<p>Six public-use files were joined one-to-one by SEQN, retaining the demographic spine.
The primary domain includes examined adults aged at least 20 with positive MEC weights,
valid sleep, valid paired blood pressure, known medication status and M2 covariates.
Weekday sleep (SLD012) was grouped into short (&lt;7 h), reference (7–9 h inclusive)
and long (&gt;9 h); censored endpoints were excluded only for continuous analyses.
Hypertension was mean SBP ≥130 or mean DBP ≥80 mmHg or current antihypertensive medication.
At least one valid positive paired reading was required; up to four attempts were used.
Medication skip paths were interpreted only when upstream answers established a negative path.
Unknown responses remained missing. Race/Hispanic origin categories are social descriptors,
not genetic proxies.</p>
<h3>Survey inference</h3>
<p>WTMEC2YR, SDMVSTRA and nested SDMVPSU specify the design (15 strata, 30 PSUs).
The full eligible design precedes restriction to analytical domains.
Taylor variance [5], Student intervals with 15 design degrees of freedom, and logit-delta
intervals for proportions are used. Residual-df alternatives are reported where positive.
Sparse estimates are flagged; screening is not full NCHS reliability certification.
M0 is unadjusted; M1 adjusts age and sex; M2 additionally adjusts education,
income-to-poverty ratio and race/Hispanic origin. M3 adds BMI and smoking.
M0–M2 share the primary domain; M2_extended and M3 share the extended domain.
M4 uses a natural cubic spline (3 df; internal knots 7 and 8 h; reference 8 h).
All secondary analyses are exploratory without multiplicity adjustment.</p>
<p>Predictive margins [6] standardize predicted prevalence over the weighted M2
complete-case covariate distribution, including joint Taylor variance of model coefficients
and the covariate distribution. Odds ratios refer to prevalence odds, not risks.</p>"""))
    flow = [(label(r["step"]), r["excluded"], r["remaining"]) for r in cohort["primary_flow"]]
    sources = [(r["dataset"],r["rows"],r["columns"],r["sha256"])
               for r in d["sources"]["datasets"]]
    parts.append(section("cohort", table("Cohort flow (unweighted)",
        ["Stage","Excluded","Remaining"], flow)+table("Official source files",
        ["Dataset","Rows","Columns","SHA-256"],sources)+
        "<p>No demographic records were lost at merge. Individual records are not published.</p>"))
    prev = desc[desc.section.eq("prevalence")]
    bench = desc[desc.section.eq("benchmark")]
    parts.append(section("descriptive", table1(desc)+table(
        "Weighted hypertension prevalence", ["Domain","N","Cases","% (95% CI)"],
        [(label(r.group),r.n,r.events,interval(r,100)) for _,r in prev.iterrows()])+
        figure(d["prevalence"],"Prevalence by weekday sleep with 95% confidence intervals",
               "Figure 1. Unadjusted weighted estimates in the primary domain.")+
        table("CDC benchmark (separate age ≥18 domain)",["Domain","N","% (95% CI)","CDC %"],
              [(label(r.group),r.n,interval(r,100),
                {"crude":"48.2","age_standardized":"45.4"}.get(r.group,"—"))
               for _,r in bench.iterrows()])+
        figure(d["benchmark"],"Pipeline prevalence compared with NCHS reference",
               "Figure 2. Approximate same-cycle comparison, not external replication.")+
        "<p>The CDC benchmark [4] uses 5,199 adults; our domain has 5,169. Differences in "
        "eligibility and reading rules prevent exact replication. Direct age standardization "
        "uses the projected 2000 US population [7].</p>"))
    sleep = c[c.term.str.startswith("sleep_weekday_category")]
    parts.append(section("regression", table("Sleep contrasts (reference: 7–9 hours)",
        ["Model","Contrast","N","OR (95% CI)","p","Residual-df p"],
        [(r.model,r.term.removeprefix("sleep_weekday_category"),r.n,
          odds(r),pval(r.p),pval(r.residual_p)) for _,r in sleep.iterrows()])+
        table("Global Wald tests",["Model","F","Numerator df","Design df","p","Residual-df p"],
              [(r.model,fmt(r.F,4),r.numerator_df,r.denominator_df,pval(r.p),
                pval(r.residual_p)) for _,r in d["joint"].iterrows()])+
        table("Model diagnostics",["Model","N","Parameters","Covariance rank","Residual df","Flag"],
              [(r.model,r.n,r["rank"],r.covariance_rank,r.residual_df,label(r.flag))
               for _,r in d["diagnostics"].iterrows()])+
        figure(d["forest"],"Odds ratios for short and long weekday sleep across models",
               "Figure 3. Design-based pointwise confidence intervals.")+
        figure(d["spline"],"Natural spline odds ratio curve relative to eight hours",
               "Figure 4. M4 conditional odds ratios; pointwise, not simultaneous intervals.")+
        "<p>M3 has zero residual df; its inference is exploratory. Sparse spline tails "
        "have wide intervals. The global M4 test is not a test of nonlinearity.</p>"))
    s = d["sensitivity"]
    parts.append(section("sensitivity", table("All sensitivity contrasts",
        ["Variant","N","Sleep","OR (95% CI)","p","Residual-df p"],
        [(label(r.variant),r.n,r.group,odds(r),pval(r.p),pval(r.residual_p))
         for _,r in s.iterrows()])+
        figure(d["sens_forest"],"Forest plot of clinical and analytical sensitivity models",
               "Figure 5. All 32 contrasts; exploratory, no multiplicity correction.")+
        f"<p>Nonlinear component test: F(2, 15) = {fmt(nl.F,4)}, p={pval(nl.p)}; "
        f"residual-df p={pval(nl.residual_p)}.</p>"+
        table("Selection diagnostics",["Domain","N","Mean age","Hypertension (%)"],
              [(r.group,r.n,fmt(r.mean_age),fmt(r.hypertension*100))
               for _,r in d["selection"].iterrows()])+
        "<p>Available-case comparisons do not correct missing-not-at-random bias.</p>"))
    parts.append(section("margins", table("Standardized prevalence and differences",
        ["Quantity","Sleep","N","Estimate (95% CI)","p"],
        [(r.kind,r.group,r.n,interval(r,100),pval(r.p)) for _,r in d["margins"].iterrows()])+
        figure(d["margin_fig"],"Adjusted prevalence by sleep category",
               "Figure 6. M2 predictive margins, percent and 95% confidence intervals.")+
        "<p>Prevalence is expressed in percent; differences are percentage points versus "
        "reference. Standardized to the selected M2 covariate distribution, not causal effects.</p>"
        ))
    audit = d["audit"]
    parts.append(section("validation", f"""
<p>Independent Python checks confirmed {audit['coefficient_count']} coefficients,
{audit['covariance_cells']} covariance entries and 43 spline contrasts.
R working-weight conventions were reconstructed independently; the covariance at the exact
IRLS limit is separately recorded. This is a numerical audit, not clinical validation.</p>"""+
        table("Maximum absolute errors by model",["Model","Covariance","Inference","Wald"],
              [(r["model"],f"{r['max_abs_covariance_error']:.3g}",
                f"{r['max_abs_inference_error']:.3g}",f"{r['max_abs_wald_error']:.3g}")
               for r in audit["models"]])+
        "<p>All 91 descriptive estimates and 32 sensitivity contrasts were independently "
        "checked. R session details and source hashes are included below.</p>"))
    parts.append(section("discussion", """
<p>Primary adjusted weekday contrasts did not reach nominal significance. Crude differences
attenuated after adjustment; this is consistent with confounding but odds ratios are
non-collapsible, so attenuation does not measure confounding alone. Alternative BP rules
were broadly consistent. Long weekend sleep and available-case crude long sleep reached
nominal significance under design-df inference, not under residual-df inference.
These exploratory results are not corrected for multiplicity, and the difference in
significance does not establish a weekday/weekend interaction.</p>
<h3>Limitations</h3>
<p>Cross-sectional timing prevents causal inference and permits reverse causation.
Reported usual sleep intervals are imperfect proxies for sleep time, with censored tails.
One examination cannot establish a clinical hypertension diagnosis. Residual confounding,
selection from missing covariates, limited public pregnancy information, age/income top coding,
and the small number of independent PSUs constrain inference. Complete cases need not
represent all US adults despite survey weights. M3 has insufficient residual design df;
M4 has sparse tails. No external cohort validation, imputation, equivalence testing,
or clinical utility evaluation was performed. No full R transitive dependency lock yet.</p>
<p>The approximate CDC benchmark supports numerical coherence, not independent replication.
Earlier literature [1–3] differs in age, definitions and adjustment; the 2015–2018 analysis
overlaps this cycle. Null significance here is not evidence that sleep is irrelevant.</p>"""))
    refs = [
        ("Sleep Duration and Hypertension: Analysis of >700,000 Adults by Age and Sex (2018)",
         "https://pubmed.ncbi.nlm.nih.gov/29852916/"),
        ("Relationship between Sleep and Hypertension: NHANES 2007–2014 (2021)",
         "https://pubmed.ncbi.nlm.nih.gov/34360157/"),
        ("Sleep and risk of hypertension in general American adults: NHANES 2015–2018 (2022)",
         "https://pubmed.ncbi.nlm.nih.gov/36129105/"),
        ("NCHS Data Brief 364: Hypertension Prevalence Among Adults, 2017–2018 (2020)",
         "https://www.cdc.gov/nchs/products/databriefs/db364.htm"),
        ("CDC NHANES variance estimation tutorial",
         "https://wwwn.cdc.gov/nchs/nhanes/tutorials/VarianceEstimation.aspx"),
        ("Graubard and Korn. Predictive Margins with Survey Data (1999)",
         "https://doi.org/10.1111/j.0006-341X.1999.00652.x"),
        ("Klein and Schoenborn. Age adjustment using the 2000 projected US population (2001)",
         "https://www.cdc.gov/nchs/data/statnt/statnt20.pdf"),
    ]
    parts.append(section("references","<ol>"+"".join(
        f'<li><a href="{esc(url)}">{esc(title)}</a></li>' for title,url in refs)+"</ol>"))
    parts.append(section("provenance", "<p>Rebuild from the repository root with "
        "<code>uv run --locked python -m nhanes_sleep.reporting</code>. Use "
        "<code>--live</code> after all analytical stages for freshly generated outputs. "
        "The report is offline-readable, with inline figures and no network resources.</p>"+
        table("Input SHA-256 fingerprints",["Aggregate file","SHA-256"],sorted(hashes.items()))+
        "<h3>R session</h3><pre>"+esc(d["session"].decode("utf-8"))+"</pre>"))
    parts.append("<footer>NHANES secondary analysis · Scientific methods and limitations "
                 "documented in the repository.</footer></main></body></html>")
    return "\n".join(parts)+"\n"


def generate(root, out, live=False):
    data, hashes = load(root,live)
    report = render(data,hashes,live).encode("utf-8")
    out.mkdir(parents=True,exist_ok=True)
    _atomic_write(out/"report.html",report)
    manifest = {"mode":"live" if live else "published", "inputs":hashes,
                "report_sha256":hashlib.sha256(report).hexdigest(),
                "sections":len(TITLES),"figures":6,"table1_estimates":80}
    _atomic_write(out/"report_manifest.json",_json_bytes(manifest))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path)
    parser.add_argument("--out",type=Path,default=Path("results/report"))
    parser.add_argument("--live",action="store_true")
    args = parser.parse_args()
    root = args.root or Path("results" if args.live else "docs/evidence")
    print(json.dumps(generate(root,args.out,args.live),sort_keys=True))


if __name__ == "__main__":
    main()
