"""Protocol-defined clinical derivations and survey domains; retain the full spine."""

import hashlib
import io
from pathlib import Path

import pandas as pd

from nhanes_sleep.ingestion import _atomic_write, _json_bytes, _read_json
from nhanes_sleep.quality import _csv_bytes, presence_column
from nhanes_sleep.sources import CYCLE, SOURCES


class CohortError(RuntimeError):
    """Invalid phase 3 input or inconsistent cohort derivation."""


UNKNOWN = "unknown"
M2_FIELDS = ("age", "sex", "race", "education", "income_ratio")
M3_FIELDS = ("bmi", "smoking")


def _n(mask: pd.Series) -> int:
    return int(mask.sum())


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sleep(raw: pd.Series, present: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Separate categorical exposure, uncensored hours and reason/status."""
    exact = raw.between(3, 13.5) & raw.mul(2).mod(1).eq(0)
    valid = present & (exact | raw.isin([2, 14]))
    category = pd.Series(UNKNOWN, index=raw.index)
    category.loc[valid & raw.lt(7)] = "short"
    category.loc[valid & raw.between(7, 9)] = "reference"
    category.loc[valid & raw.gt(9)] = "long"
    status = pd.Series("invalid", index=raw.index)
    status.loc[raw.isna()] = "blank"
    status.loc[exact] = "exact"
    status.loc[raw.eq(2)] = "left_censored"
    status.loc[raw.eq(14)] = "right_censored"
    status.loc[~present] = "source_absent"
    return category, raw.where(present & exact), status


def medication(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Follow BPQ020 -> BPQ040A -> BPQ050A, rejecting inconsistent paths."""
    a, b, c = (frame[k] for k in ("BPQ020", "BPQ040A", "BPQ050A"))
    present = frame["has_bpq_j"] & frame["RIDAGEYR"].ge(16)
    skip_no = present & a.eq(2) & b.isna() & c.isna()
    skip_advice_no = present & a.eq(1) & b.eq(2) & c.isna()
    reached = present & a.eq(1) & b.eq(1)
    result = pd.Series(float("nan"), index=frame.index)
    status = pd.Series("unknown_response", index=frame.index)
    status.loc[present & (
        (~a.eq(1) & (b.notna() | c.notna())) | (~b.eq(1) & c.notna())
    )] = "inconsistent_skip"
    result.loc[skip_no | skip_advice_no | (reached & c.eq(2))] = 0.0
    result.loc[reached & c.eq(1)] = 1.0
    status.loc[skip_no] = "negative_skip_no_diagnosis"
    status.loc[skip_advice_no] = "negative_skip_no_advice"
    status.loc[reached & c.eq(1)] = "observed_yes"
    status.loc[reached & c.eq(2)] = "observed_no"
    status.loc[~frame["has_bpq_j"]] = "source_absent"
    status.loc[frame["has_bpq_j"] & ~frame["RIDAGEYR"].ge(16)] = "outside_target"
    return result, status


def smoking(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    a, b = frame["SMQ020"], frame["SMQ040"]
    present = frame["has_smq_j"] & frame["RIDAGEYR"].ge(18)
    category = pd.Series(UNKNOWN, index=frame.index)
    status = pd.Series("unknown_response", index=frame.index)
    never = present & a.eq(2) & b.isna()
    former = present & a.eq(1) & b.eq(3)
    current = present & a.eq(1) & b.isin([1, 2])
    category.loc[never] = "never"
    category.loc[former] = "former"
    category.loc[current] = "current"
    status.loc[present & ~a.eq(1) & b.notna()] = "inconsistent_skip"
    status.loc[never] = "negative_skip"
    status.loc[former | current] = "observed"
    status.loc[~frame["has_smq_j"]] = "source_absent"
    status.loc[frame["has_smq_j"] & ~frame["RIDAGEYR"].ge(18)] = "outside_target"
    return category, status


def pressure(
    frame: pd.DataFrame, readings: int = 4, *, allow_zero_diastolic: bool = False,
) -> pd.DataFrame:
    """Use paired even readings, systolic > diastolic and CDC upper SBP bound."""
    systolic, diastolic, valid, partial, invalid, zeros = [], [], [], [], [], []
    present = frame["has_bpx_j"]
    for i in range(1, readings + 1):
        s, d = frame[f"BPXSY{i}"], frame[f"BPXDI{i}"]
        both = present & s.notna() & d.notna()
        zero = both & d.eq(0)
        good = (
            both & s.gt(0) & s.le(300) & s.gt(d)
            & s.mod(2).eq(0) & d.mod(2).eq(0)
            & (d.ge(0) if allow_zero_diastolic else d.gt(0))
        )
        systolic.append(s.where(good))
        diastolic.append(d.where(good))
        valid.append(good)
        partial.append(present & (s.notna() ^ d.notna()))
        invalid.append(both & ~good & ~zero)
        zeros.append(zero)
    return pd.DataFrame({
        "n_pairs": pd.concat(valid, axis=1).sum(axis=1).astype("int64"),
        "mean_sbp": pd.concat(systolic, axis=1).mean(axis=1),
        "mean_dbp": pd.concat(diastolic, axis=1).mean(axis=1),
        "partial_pairs": pd.concat(partial, axis=1).sum(axis=1).astype("int64"),
        "invalid_pairs": pd.concat(invalid, axis=1).sum(axis=1).astype("int64"),
        "zero_dbp_pairs": pd.concat(zeros, axis=1).sum(axis=1).astype("int64"),
    })


def hypertension(bp: pd.DataFrame, med: pd.Series, sbp: int, dbp: int) -> pd.Series:
    known = bp["n_pairs"].gt(0) & med.notna()
    positive = bp["mean_sbp"].ge(sbp) | bp["mean_dbp"].ge(dbp) | med.eq(1)
    return positive.astype("float64").where(known)


def _complete(frame: pd.DataFrame, fields: tuple[str, ...]) -> pd.Series:
    result = pd.Series(True, index=frame.index)
    for name in fields:
        result &= frame[name].notna() & frame[name].ne(UNKNOWN)
    return result


def _design(frame: pd.DataFrame) -> pd.Series:
    w = frame["WTMEC2YR"]
    ids = frame[["SDMVSTRA", "SDMVPSU"]]
    return (
        frame["RIDSTATR"].eq(2) & w.gt(0) & w.lt(float("inf"))
        & ids.notna().all(axis=1) & ids.gt(0).all(axis=1)
        & ids.mod(1).eq(0).all(axis=1)
    )


def derive(raw: pd.DataFrame) -> pd.DataFrame:
    """Keep raw columns, flags and one row per respondent. Never subset the design."""
    if raw["SEQN"].isna().any() or raw["SEQN"].duplicated().any():
        raise CohortError("Invalid input identifiers")
    out = raw.copy()
    age = raw["RIDAGEYR"]
    out["age"] = age.where(age.between(0, 80) & age.mod(1).eq(0))
    out["age_topcoded"] = age.eq(80)
    out["sex"] = raw["RIAGENDR"].map({1: "male", 2: "female"}).fillna(UNKNOWN)
    out["race"] = raw["RIDRETH3"].map({
        1: "mexican_american", 2: "other_hispanic", 3: "non_hispanic_white",
        4: "non_hispanic_black", 6: "non_hispanic_asian", 7: "other_multiracial",
    }).fillna(UNKNOWN)
    out["education"] = raw["DMDEDUC2"].map({
        1: "high_school_or_below", 2: "high_school_or_below", 3: "high_school_or_below",
        4: "some_college", 5: "college_graduate",
    }).where(age.ge(20)).fillna(UNKNOWN)
    out["income_ratio"] = raw["INDFMPIR"].where(raw["INDFMPIR"].between(0, 5))
    out["bmi"] = raw["BMXBMI"].where(raw["has_bmx_j"] & raw["BMXBMI"].gt(0))
    out["pregnancy_status"] = raw["RIDEXPRG"].map({
        1: "pregnant", 2: "not_pregnant", 3: "indeterminate",
    }).fillna("not_observed")
    for day, variable in (("weekday", "SLD012"), ("weekend", "SLD013")):
        cat, hours, status = sleep(raw[variable], raw["has_slq_j"] & age.ge(16))
        out[f"sleep_{day}_category"] = cat
        out[f"sleep_{day}_hours"] = hours
        out[f"sleep_{day}_status"] = status
    out["antihypertensive"], out["medication_status"] = medication(raw)
    out["smoking"], out["smoking_status"] = smoking(raw)
    bp = pressure(raw)
    first3 = pressure(raw, 3)
    zero_inclusive = pressure(raw, allow_zero_diastolic=True)
    for prefix, measures in (("bp", bp), ("bp3", first3), ("bp_zero", zero_inclusive)):
        for name in measures:
            field = name if prefix == "bp" and name.startswith("mean_") else f"{prefix}_{name}"
            out[field] = measures[name]
    med = out["antihypertensive"]
    out["hypertension_130_80"] = hypertension(bp, med, 130, 80)
    out["hypertension_140_90"] = hypertension(bp, med, 140, 90)
    out["hypertension_first3"] = hypertension(first3, med, 130, 80)
    out["hypertension_zero_inclusive"] = hypertension(zero_inclusive, med, 130, 80)
    out["medication_only_positive"] = med.eq(1) & bp["n_pairs"].eq(0)
    out["design_eligible"] = _design(raw)
    out["adult_domain"] = out["design_eligible"] & out["age"].ge(20)
    out["outcome_domain"] = out["adult_domain"] & out["hypertension_130_80"].notna()
    out["m0_available"] = out["outcome_domain"] & out["sleep_weekday_category"].ne(UNKNOWN)
    out["m1_available"] = out["m0_available"] & _complete(out, ("age", "sex"))
    out["primary_complete_case"] = out["m0_available"] & _complete(out, M2_FIELDS)
    out["extended_complete_case"] = out["primary_complete_case"] & _complete(out, M3_FIELDS)
    out["continuous_domain"] = (
        out["primary_complete_case"] & out["sleep_weekday_hours"].notna()
    )
    out["weekend_complete_case"] = (
        out["outcome_domain"] & _complete(out, M2_FIELDS)
        & out["sleep_weekend_category"].ne(UNKNOWN)
    )
    out["two_pair_domain"] = out["primary_complete_case"] & bp["n_pairs"].ge(2)
    out["exclude_pregnancy_domain"] = (
        out["primary_complete_case"] & out["pregnancy_status"].ne("pregnant")
    )
    out["zero_inclusive_domain"] = (
        out["adult_domain"] & out["hypertension_zero_inclusive"].notna()
        & out["sleep_weekday_category"].ne(UNKNOWN) & _complete(out, M2_FIELDS)
    )
    out["benchmark_domain"] = (
        out["design_eligible"] & out["age"].ge(18)
        & out["pregnancy_status"].ne("pregnant") & out["hypertension_first3"].notna()
    )
    reason = pd.Series("included_primary", index=out.index)
    steps = [
        ("missing_m2_covariates", _complete(out, M2_FIELDS)),
        ("missing_weekday_sleep", out["sleep_weekday_category"].ne(UNKNOWN)),
        ("unknown_medication", med.notna()),
        ("no_valid_positive_bp_pair", bp["n_pairs"].gt(0)),
        ("age_below_20_or_unknown", out["age"].ge(20)),
        ("not_design_eligible", out["design_eligible"]),
    ]
    for label, good in steps:
        reason.loc[~good] = label
    out["primary_exclusion_reason"] = reason
    if not reason.eq("included_primary").equals(out["primary_complete_case"]):
        raise CohortError("Primary flow and domain disagree")
    return out


def _counts(series: pd.Series) -> dict:
    return {str(k): int(v) for k, v in series.value_counts(dropna=False).sort_index().items()}


def _domain(frame: pd.DataFrame, name: str) -> dict:
    subset = frame.loc[frame[name]]
    pairs = subset[["SDMVSTRA", "SDMVPSU"]].drop_duplicates()
    strata = int(pairs["SDMVSTRA"].nunique())
    psus = len(pairs)
    singleton = int(pairs.groupby("SDMVSTRA").size().eq(1).sum())
    return {
        "n": len(subset), "strata_present": strata, "nested_psus_present": psus,
        "singleton_strata_present": singleton, "observed_psus_minus_strata": psus - strata,
    }


def summarize(frame: pd.DataFrame) -> dict:
    domains = (
        "design_eligible", "adult_domain", "outcome_domain", "m0_available", "m1_available",
        "primary_complete_case", "extended_complete_case", "continuous_domain",
        "weekend_complete_case", "two_pair_domain", "exclude_pregnancy_domain",
        "zero_inclusive_domain", "benchmark_domain",
    )
    results = {name: _domain(frame, name) for name in domains}
    adult = frame.loc[frame["adult_domain"]]
    primary = frame.loc[frame["primary_complete_case"]]
    remaining = len(frame)
    flow = [{"step": "demographic_spine", "excluded": 0, "remaining": remaining}]
    reasons = _counts(frame["primary_exclusion_reason"])
    for label in (
        "not_design_eligible", "age_below_20_or_unknown", "no_valid_positive_bp_pair",
        "unknown_medication", "missing_weekday_sleep", "missing_m2_covariates",
    ):
        excluded = reasons.get(label, 0)
        remaining -= excluded
        flow.append({"step": label, "excluded": excluded, "remaining": remaining})
    if remaining != len(primary) or sum(reasons.values()) != len(frame):
        raise CohortError("Cohort flow not conserved")
    return {
        "report_version": 1, "cycle": CYCLE, "protocol": "v0.2",
        "scope": "unweighted cohort construction; no prevalence or regression estimates",
        "rows_retained": len(frame), "columns": len(frame.columns),
        "domains": results, "primary_flow": flow, "exclusion_reasons": reasons,
        "all_record_diagnostics": {
            "medication_status": _counts(frame["medication_status"]),
            "smoking_status": _counts(frame["smoking_status"]),
            "weekday_sleep_status": _counts(frame["sleep_weekday_status"]),
            "weekend_sleep_status": _counts(frame["sleep_weekend_status"]),
            "pregnancy_status": _counts(frame["pregnancy_status"]),
        },
        "adult_domain_diagnostics": {
            "bp_pair_counts": _counts(adult["bp_n_pairs"]),
            "partial_bp_pairs": int(adult["bp_partial_pairs"].sum()),
            "invalid_nonzero_bp_pairs": int(adult["bp_invalid_pairs"].sum()),
            "zero_diastolic_pairs": int(adult["bp_zero_dbp_pairs"].sum()),
            "medication_only_positive_without_bp": _n(adult["medication_only_positive"]),
            "missing_m2": {k: _n(~_complete(adult, (k,))) for k in M2_FIELDS},
            "missing_m3": {k: _n(~_complete(adult, (k,))) for k in M3_FIELDS},
            "age_topcoded": _n(adult["age_topcoded"]),
            "weekday_sleep_categories": _counts(adult["sleep_weekday_category"]),
        },
        "primary_sleep_categories": _counts(primary["sleep_weekday_category"]),
        "notes": [
            "Counts are unweighted; domain membership is not clinical prevalence.",
            "All positive-weight examined design records are retained, even outside domains.",
            "Observed domain PSU counts are diagnostics, "
            "not final survey variance degrees of freedom.",
            "M0–M2 share primary_complete_case; "
            "M2/M3 extended comparison uses extended_complete_case.",
            "Public pregnancy status is limited; benchmark is an approximation.",
        ],
    }


def validate_codebooks(frame: pd.DataFrame) -> None:
    """Independent published frequencies for questionnaire paths and sleep censor codes."""
    checks = [
        (frame["antihypertensive"].eq(1), 1650, "medication yes"),
        (frame["antihypertensive"].eq(0), 4498, "medication no"),
        (frame["smoking"].eq("never"), 3497, "never smoking"),
        (frame["smoking"].eq("former"), 1338, "former smoking"),
        (frame["smoking"].eq("current"), 1021, "current smoking"),
        (frame["sleep_weekday_status"].eq("left_censored"), 27, "weekday low censor"),
        (frame["sleep_weekday_status"].eq("right_censored"), 13, "weekday high censor"),
        (frame["sleep_weekend_status"].eq("left_censored"), 12, "weekend low censor"),
        (frame["sleep_weekend_status"].eq("right_censored"), 31, "weekend high censor"),
        (frame["design_eligible"], 8704, "MEC design"),
        (frame["pregnancy_status"].eq("pregnant"), 55, "known pregnancy"),
    ]
    for mask, expected, label in checks:
        if _n(mask) != expected:
            raise CohortError(f"Codebook frequency mismatch: {label}")


def render_report(report: dict) -> str:
    lines = [
        "# Phase 4 — NHANES cohort construction", "",
        "Unweighted counts; no prevalence or association estimates. "
        "Full demographic spine retained.",
        "", "## Sequential primary cohort flow", "", "```mermaid", "flowchart TD",
    ]
    flow = report["primary_flow"]
    lines.append(f'  n0["Demographic spine: {flow[0]["remaining"]:,}"]')
    for i, step in enumerate(flow[1:], 1):
        label = step["step"].replace("_", " ")
        lines.append(f'  n{i-1} --> n{i}["Remaining: {step["remaining"]:,}"]')
        lines.append(f'  n{i-1} --> x{i}["Excluded: {step["excluded"]:,} — {label}"]')
    lines.extend(["```", "", "| Step | Excluded | Remaining |", "| --- | ---: | ---: |"])
    for step in flow:
        lines.append(f"| {step['step']} | {step['excluded']:,} | {step['remaining']:,} |")
    lines.extend(["", "## Domains", "",
                  "| Domain | N | Strata present | Nested PSUs | Singleton strata |",
                  "| --- | ---: | ---: | ---: | ---: |"])
    for name, row in report["domains"].items():
        lines.append(f"| {name} | {row['n']:,} | {row['strata_present']} | "
                     f"{row['nested_psus_present']} | {row['singleton_strata_present']} |")
    for name in ("all_record_diagnostics", "adult_domain_diagnostics", "primary_sleep_categories"):
        lines.extend(["", f"## {name.replace('_', ' ').capitalize()}", ""])
        for key, value in report[name].items():
            details = "; ".join(f"{k}={v}" for k, v in value.items()) if isinstance(
                value, dict
            ) else str(value)
            lines.append(f"- {key}: {details}")
    lines.extend(["", "## Provenance and limitations", "",
                  f"- Input SHA-256: {report['input_sha256']}",
                  f"- Output SHA-256: {report['output']['sha256']}",
                  f"- Retained rows: {report['rows_retained']:,}",
                  "- Participant-level outputs are not published.", ""])
    lines.extend(f"- {note}" for note in report["notes"])
    return "\n".join(lines) + "\n"


def load_input(path: Path, reference: Path) -> tuple[pd.DataFrame, str]:
    report = _read_json(reference)
    if report.get("cycle") != CYCLE or report.get("report_version") != 2:
        raise CohortError("Expected Phase 3 validated quality evidence")
    if report.get("status") != "pass":
        raise CohortError("Phase 3 status is not pass")
    data = path.read_bytes()
    digest = _sha(data)
    if digest != report.get("output", {}).get("sha256"):
        raise CohortError("Merged input SHA-256 differs from validated Phase 3")
    columns = list(dict.fromkeys(c for s in SOURCES for c in s.required_columns))
    dtypes = {c: "float64" for c in columns}
    dtypes["SEQN"] = "int64"
    dtypes.update({presence_column(s): "bool" for s in SOURCES[1:]})
    raw = pd.read_csv(io.BytesIO(data), dtype=dtypes, float_precision="round_trip")
    if (
        set(raw.columns) != set(dtypes) or list(raw.columns) != report["merge"]["column_names"]
        or len(raw) != 9254 or raw["SEQN"].nunique() != 9254
        or not raw["SEQN"].is_monotonic_increasing
    ):
        raise CohortError("Phase 3 input shape or keys mismatch")
    return raw, digest


def run_cohort(
    path: Path, reference: Path, output: Path, report_path: Path, markdown: Path,
) -> dict:
    destinations = [p.resolve() for p in (output, report_path, markdown)]
    if len(set(destinations)) != 3 or set(destinations) & {path.resolve(), reference.resolve()}:
        raise CohortError("Output paths must be distinct from inputs")
    raw, digest = load_input(path, reference)
    frame = derive(raw)
    validate_codebooks(frame)
    report = summarize(frame)
    if len(frame) != len(raw) or not frame["SEQN"].equals(raw["SEQN"]):
        raise CohortError("Demographic spine changed")
    payload = _csv_bytes(frame)
    report["input_sha256"] = digest
    report["quality_reference_sha256"] = _sha(reference.read_bytes())
    report["output"] = {"sha256": _sha(payload), "bytes": len(payload), "exact_roundtrip": True}
    md = render_report(report).encode()
    json_payload = _json_bytes(report)
    _atomic_write(output, payload)
    _atomic_write(markdown, md)
    _atomic_write(report_path, json_payload)
    return {
        "status": "ok", "retained": len(frame),
        "primary": report["domains"]["primary_complete_case"]["n"],
        "extended": report["domains"]["extended_complete_case"]["n"],
    }
