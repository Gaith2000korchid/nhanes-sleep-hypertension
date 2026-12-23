"""Independent score-sandwich audit of survey logistic inference and natural splines."""

import argparse
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from nhanes_sleep.descriptive import load_cohort
from nhanes_sleep.ingestion import _atomic_write, _json_bytes
from nhanes_sleep.regression import DOMAINS, irls, matrix

ATOL = 1e-8
RTOL = 1e-6


def beta_fraction(a, b, x):
    """Continued fraction for the regularized incomplete beta function."""
    tiny = 1e-300

    def safe(v):
        return v if abs(v) > tiny else tiny

    c = 1.0
    d = 1 / safe(1 - (a+b)*x/(a+1))
    h = d
    for m in range(1, 501):
        aa = m*(b-m)*x/((a+2*m-1)*(a+2*m))
        d = 1/safe(1+aa*d)
        c = safe(1+aa/c)
        h *= d*c
        aa = -(a+m)*(a+b+m)*x/((a+2*m)*(a+2*m+1))
        d = 1/safe(1+aa*d)
        c = safe(1+aa/c)
        delta = d*c
        h *= delta
        if abs(delta-1) < 3e-14:
            return h
    raise ArithmeticError("Incomplete beta did not converge")


def ibeta(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(
        math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)
        + a*math.log(x)+b*math.log1p(-x)
    )
    if x < (a+1)/(a+b+2):
        return front*beta_fraction(a,b,x)/a
    return 1-front*beta_fraction(b,a,1-x)/b


def t_p(t, df):
    return ibeta(df/2, .5, df/(df+t*t))


def f_p(f, num, df):
    return ibeta(df/2, num/2, df/(df+num*f))


def critical(df):
    lo, hi = 0., 100.
    for _ in range(60):
        mid = (lo+hi)/2
        if t_p(mid, df) > .05:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def inference(b, se, df):
    b, se = np.asarray(b), np.asarray(se)
    q = critical(df)
    p = np.array([t_p(float(v/s),df) if s>0 else np.nan
                  for v,s in zip(b,se,strict=True)])
    return np.column_stack((b,se,np.exp(b),np.exp(b-q*se),np.exp(b+q*se),p))


def glm_iteration(x, y, w, epsilon=1e-10):
    """Reconstruct R binomial initialization and deviance stopping convention."""
    w = w/w.mean()
    mu = (w*y+.5)/(w+1)

    def dev(p):
        return -2*float(np.sum(w*(y*np.log(p)+(1-y)*np.log1p(-p))))

    old = dev(mu)
    for i in range(1,101):
        previous = mu.copy()
        eta = np.log(mu/(1-mu))
        curvature = mu*(1-mu)
        root = np.sqrt(w*curvature)
        z = eta+(y-mu)/curvature
        b = np.linalg.lstsq(x*root[:,None],z*root,rcond=None)[0]
        mu = 1/(1+np.exp(-(x@b)))
        new = dev(mu)
        if abs(new-old)/(.1+abs(new)) < epsilon:
            return b,previous,i
        old = new
    raise ArithmeticError("GLM deviance did not converge")


def sandwich(x, y, w, b, full_keys, mask, previous_mu=None):
    """Full design PSU sums of estimating scores; no residual-df scaling.

    All out-of-domain observations contribute zero. Weights can be rescaled
    by a common constant because bread and meat scale consistently.
    """
    w = w/w.mean()
    mu = 1/(1+np.exp(-(x@b)))
    curvature = mu*(1-mu)
    working = curvature if previous_mu is None else previous_mu*(1-previous_mu)
    H = x.T@((w*working)[:,None]*x)
    scores = np.zeros((len(full_keys),x.shape[1]))
    scores[mask] = (w*(y-mu)*working/curvature)[:,None]*x
    meat = np.zeros_like(H)
    for stratum in np.unique(full_keys[:,0]):
        take = full_keys[:,0]==stratum
        psu = np.unique(full_keys[take,1])
        if len(psu)<2:
            raise ValueError("Singleton stratum")
        totals = np.array([scores[take & (full_keys[:,1]==p)].sum(axis=0) for p in psu])
        centered = totals-totals.mean(axis=0)
        meat += len(psu)/(len(psu)-1)*(centered.T@centered)
    bread = np.linalg.solve(H,np.eye(H.shape[0]))
    V = bread@meat@bread.T
    return (V+V.T)/2


def natural(hours, knots):
    """Independent truncated-power natural cubic basis (linear + two nonlinear)."""
    x = np.asarray(hours, dtype=float)
    a,k1,k2,z = knots
    if not a<k1<k2<z:
        raise ValueError("Non-distinct spline knots")

    def d(k):
        return (np.maximum(x-k,0)**3-np.maximum(x-z,0)**3)/(z-k)

    scale = z-a
    return np.column_stack(((x-a)/scale,(d(a)-d(k2))/scale**2,
                            (d(k1)-d(k2))/scale**2))


def compare(label, actual, expected, *, atol=ATOL, rtol=RTOL):
    actual, expected = np.asarray(actual), np.asarray(expected)
    if actual.shape != expected.shape:
        raise ValueError(f"{label}: shape mismatch")
    np.testing.assert_allclose(actual,expected,atol=atol,rtol=rtol,
                               equal_nan=True,err_msg=label)
    delta = np.abs(actual-expected)
    return float(np.nanmax(delta)) if np.isfinite(delta).any() else 0.


def compare_replay(reference, replay):
    """Exact schema and labels; tolerant floating-point comparison across runners."""
    errors = {}
    for name in ("coefficients.csv","diagnostics.csv","joint.csv","spline.csv","spline_info.csv"):
        old = pd.read_csv(reference/name)
        new = pd.read_csv(replay/name)
        if list(old.columns)!=list(new.columns) or old.shape!=new.shape:
            raise ValueError(f"{name}: replay schema mismatch")
        errors[name] = 0.
        for col in old:
            if pd.api.types.is_float_dtype(old[col]):
                delta = compare(name+"/"+col,new[col],old[col],atol=1e-10,rtol=1e-10)
                errors[name] = max(errors[name],delta)
            else:
                pd.testing.assert_series_equal(old[col],new[col],check_exact=True)
    return errors


def audit(raw, reference, generated, out):
    c = pd.read_csv(reference/"coefficients.csv")
    j = pd.read_csv(reference/"joint.csv").set_index("model")
    s = pd.read_csv(reference/"spline.csv")
    info = pd.read_csv(reference/"spline_info.csv").iloc[0]
    diag = pd.read_csv(reference/"diagnostics.csv").set_index("model")
    cov = pd.read_csv(generated/"r_covariance.csv")
    rb = pd.read_csv(generated/"r_basis.csv")
    keys = raw[["SDMVSTRA","SDMVPSU"]].to_numpy()
    df = len(np.unique(keys,axis=0))-len(np.unique(keys[:,0]))
    if df != 15 or len(raw)!=8704 or set(c.model)!=set(DOMAINS):
        raise ValueError("Unexpected design or models")
    results = []
    for model,n in DOMAINS.items():
        domain = ("continuous_domain" if model=="M4" else
                  "extended_complete_case" if model in ("M2_extended","M3") else
                  "primary_complete_case")
        mask = raw[domain].to_numpy(dtype=bool)
        sample = raw.loc[mask]
        rows = c.loc[c.model.eq(model)].set_index("term")
        terms = list(rows.index)
        if len(sample)!=n or rows.n.ne(n).any() or rows.df.ne(df).any():
            raise ValueError("Model domain mismatch")
        if rows.events.ne(sample.hypertension_130_80.sum()).any():
            raise ValueError("Event count mismatch")
        X = matrix(sample,model if model!="M4" else "M2")
        if model=="M4":
            hours = sample.sleep_weekday_hours.to_numpy()
            knots = np.r_[hours.min(),np.quantile(hours,[1/3,2/3]),hours.max()]
            compare("knots",knots,[info.boundary_low,info.knot1,info.knot2,info.boundary_high])
            if not np.array_equal(rb.hours,s.hours):
                raise ValueError("Spline grid mismatch")
            # Map independent natural basis into R's coordinate system using four
            # fixed anchor points. Verify the mapping on all remaining grid points.
            independent = np.column_stack((np.ones(len(rb)),natural(rb.hours,knots)))
            native = rb.drop(columns="hours")
            spline_terms = list(native.columns)
            anchors = [0,12,24,len(rb)-1]
            transform = np.linalg.solve(independent[anchors],native.to_numpy()[anchors])
            basis_error = compare("natural basis",independent@transform,native)
            # Fit in the independently constructed basis, not the R basis.
            X = X.drop(columns=["sleep_weekday_categoryshort","sleep_weekday_categorylong"])
            basis = natural(hours,knots)
            for i in range(3):
                X[spline_terms[i]] = basis[:,i]
            X = X.loc[:,terms]
        else:
            X = X.loc[:,terms]
        x = X.to_numpy()
        y = sample.hypertension_130_80.to_numpy()
        w = sample.WTMEC2YR.to_numpy()
        b_exact = irls(x,y,w)
        V_exact = sandwich(x,y,w,b_exact,keys,mask)
        b,previous,iterations = glm_iteration(x,y,w)
        compare(model+' independent point estimate',b,b_exact)
        if iterations != diag.loc[model,'iterations']:
            raise ValueError('GLM iteration count mismatch')
        V = sandwich(x,y,w,b,keys,mask,previous_mu=previous)
        if model=="M4":
            # Native coefficient mapping: X_native=X_independent @ A.
            A = np.eye(len(terms))
            ix = [terms.index(t) for t in spline_terms]
            A[np.ix_([0,*ix],ix)] = transform
            inv = np.linalg.inv(A)
            b = inv@b
            V = inv@V@inv.T
            V_exact = inv@V_exact@inv.T
        else:
            ix = [i for i,t in enumerate(terms) if t.startswith("sleep_weekday_category")]
        rc = cov.loc[cov.model.eq(model)]
        if len(rc)!=len(terms)**2 or rc.duplicated(["term_row","term_col"]).any():
            raise ValueError("Covariance shape mismatch")
        R = rc.pivot(index="term_row",columns="term_col",values="covariance")
        R = R.loc[terms,terms].to_numpy()
        cov_error = compare(model+" full covariance",V,R)
        if np.linalg.eigvalsh(V).min() < -ATOL:
            raise ValueError("Covariance not positive semidefinite")
        se = np.sqrt(np.diag(V))
        fields = ["log_or","se","or","lower","upper","p"]
        inf_error = compare(model+" coefficients and inference",inference(b,se,df),rows[fields])
        rd = df+1-len(terms)
        if rd != diag.loc[model,"residual_df"] or rows.residual_df.ne(rd).any():
            raise ValueError("Residual degrees of freedom mismatch")
        residual = rows[["residual_lower","residual_upper","residual_p"]]
        if rd>0:
            compare(model+" residual inference",inference(b,se,rd)[:,3:],residual)
        elif not residual.isna().all().all():
            raise ValueError("Invalid residual inference")
        bb = b[ix]
        VV = V[np.ix_(ix,ix)]
        f = float(bb@np.linalg.solve(VV,bb)/len(ix))
        jj = j.loc[model]
        if jj.numerator_df!=len(ix) or jj.denominator_df!=df:
            raise ValueError("Wald degrees of freedom mismatch")
        wald_error = compare(model+" Wald",[f,f_p(f,len(ix),df)],[jj.F,jj.p])
        if rd>0:
            compare("residual Wald",f_p(f,len(ix),rd),jj.residual_p)
        elif not pd.isna(jj.residual_p):
            raise ValueError("Invalid residual Wald")
        item = {"model":model,"n":n,"parameters":len(b),"covariance_cells":V.size,
                "max_abs_exact_limit_covariance_difference":float(np.max(abs(V_exact-R))),
                "max_abs_covariance_error":cov_error,"max_abs_inference_error":inf_error,
                "max_abs_wald_error":wald_error,"residual_df":rd,
                "covariance_rank":int(np.linalg.matrix_rank(V,tol=1e-9))}
        if model=="M4":
            native_values = independent@transform
            L = native_values-native_values[rb.hours.eq(8)][0]
            vals = L@bb
            ses = np.sqrt(np.maximum(0,np.einsum("ij,jk,ik->i",L,VV,L)))
            item["spline_grid_points"] = len(s)
            item["max_abs_basis_error"] = basis_error
            item["max_abs_spline_error"] = compare("spline contrasts",
                inference(vals,ses,df),s[fields])
            observed = [int((hours==v).sum()) for v in rb.hours]
            compare("spline support",observed,s.observed_n,atol=0,rtol=0)
        results.append(item)
    result = {"status":"pass","models":results,"design_df":df,
              "absolute_tolerance":ATOL,"relative_tolerance":RTOL,
              "coefficient_count":sum(r["parameters"] for r in results),
              "covariance_cells":sum(r["covariance_cells"] for r in results)}
    _atomic_write(out/"audit.json",_json_bytes(result))
    lines = ["# Phase 7 — independent statistical audit","",
             "Independent NumPy IRLS, full-design Taylor score sandwich,",
             "R GLM stopping/working-weight convention reconstructed independently.",
             "incomplete-beta t/F probabilities and natural truncated-power spline basis.",
             "", "| Model | Parameters | Covariance cells | Max covariance error | "
             "Max inference error | Max Wald error |",
             "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in results:
        lines.append(f"| {r['model']} | {r['parameters']} | {r['covariance_cells']} | "
                     f"{r['max_abs_covariance_error']:.3g} | "
                     f"{r['max_abs_inference_error']:.3g} | {r['max_abs_wald_error']:.3g} |")
    lines += ["","M3 remains exploratory: covariance rank is limited and residual df=0.",
              "Numerical agreement is not clinical validation or proof of no association.",
              "Spline intervals are pointwise; sensitivity analyses remain separate."]
    _atomic_write(out/"audit.md",("\n".join(lines)+"\n").encode())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=Path("data/processed/cohort.csv"))
    parser.add_argument("--reference",type=Path,default=Path("docs/evidence/phase6"))
    parser.add_argument("--out",type=Path,default=Path("results/statistical_audit"))
    parser.add_argument("--replay",type=Path,default=Path("results/regression"))
    args = parser.parse_args()
    replay_errors = compare_replay(args.reference,args.replay)
    raw = load_cohort(args.input,Path("docs/evidence/phase4_cohort.json"))
    args.out.mkdir(parents=True,exist_ok=True)
    subprocess.run(["Rscript","analysis/survey_covariance.R",str(args.input),str(args.out)],
                   check=True)
    result = audit(raw,args.reference,args.out,args.out)
    _atomic_write(args.out/"replay.json",_json_bytes(replay_errors))
    print(f"Audited {result['coefficient_count']} coefficients, "
          f"{result['covariance_cells']} covariance cells")


if __name__=="__main__":
    main()
