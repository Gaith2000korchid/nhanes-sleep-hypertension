"""Synthetic known-answer clinical derivation and domain tests."""

from pathlib import Path

import pandas as pd
import pytest

from nhanes_sleep.cli import main
from nhanes_sleep.cohort import (
    CohortError,
    derive,
    hypertension,
    medication,
    pressure,
    sleep,
    smoking,
    summarize,
    validate_codebooks,
)
from nhanes_sleep.sources import SOURCES


@pytest.mark.parametrize(
    "value,category,status,hours",
    [(2, "short", "left_censored", None), (6.5, "short", "exact", 6.5),
     (7, "reference", "exact", 7), (9, "reference", "exact", 9),
     (9.5, "long", "exact", 9.5), (14, "long", "right_censored", None),
     (2.5, "unknown", "invalid", None), (7.2, "unknown", "invalid", None),
     (float("nan"), "unknown", "blank", None)],
)
def test_sleep(value, category, status, hours):
    c, h, s = sleep(pd.Series([value]), pd.Series([True]))
    assert c[0] == category and s[0] == status
    assert pd.isna(h[0]) if hours is None else h[0] == hours


@pytest.mark.parametrize(
    "a,b,c,expected,status",
    [(2, None, None, 0, "negative_skip_no_diagnosis"),
     (1, 2, None, 0, "negative_skip_no_advice"),
     (1, 1, 1, 1, "observed_yes"), (1, 1, 2, 0, "observed_no"),
     (9, None, None, None, "unknown_response"),
     (1, 7, None, None, "unknown_response"),
     (1, 1, 9, None, "unknown_response"),
     (1, 1, None, None, "unknown_response"),
     (2, None, 1, None, "inconsistent_skip"),
     (1, 2, 2, None, "inconsistent_skip"),
     (None, 1, 1, None, "inconsistent_skip")],
)
def test_medication_paths(a, b, c, expected, status):
    frame = pd.DataFrame({
        "BPQ020": [a], "BPQ040A": [b], "BPQ050A": [c],
        "has_bpq_j": [True], "RIDAGEYR": [40],
    })
    value, reason = medication(frame)
    assert reason[0] == status
    assert pd.isna(value[0]) if expected is None else value[0] == expected


@pytest.mark.parametrize(
    "a,b,category,status",
    [(2, None, "never", "negative_skip"), (1, 3, "former", "observed"),
     (1, 1, "current", "observed"), (1, 2, "current", "observed"),
     (1, 9, "unknown", "unknown_response"),
     (2, 3, "unknown", "inconsistent_skip"),
     (9, None, "unknown", "unknown_response")],
)
def test_smoking_paths(a, b, category, status):
    raw = pd.DataFrame({
        "SMQ020": [a], "SMQ040": [b], "RIDAGEYR": [40], "has_smq_j": [True],
    })
    value, reason = smoking(raw)
    assert value[0] == category and reason[0] == status


@pytest.fixture
def raw():
    columns = list(dict.fromkeys(c for s in SOURCES for c in s.required_columns))
    f = pd.DataFrame(1.0, index=range(5), columns=columns)
    f["SEQN"] = range(1, 6)
    for s in SOURCES[1:]:
        f[f"has_{s.name.lower()}"] = True
    f["RIDAGEYR"] = [40., 17., 50., 30., 80.]
    f["RIDSTATR"] = [2., 2., 2., 1., 2.]
    f["WTMEC2YR"] = [100., 100., 100., 0., 100.]
    f["SDMVSTRA"] = [1., 1., 1., 1., 2.]
    f["SDMVPSU"] = [1., 2., 2., 1., 1.]
    f["SLD012"] = [7., 8., 2., 8., 9.]
    f["SLD013"] = 8.0
    f["INDFMPIR"] = [1., 1., float("nan"), 1., 2.]
    f["BMXBMI"] = [25., 25., 25., 25., float("nan")]
    f["RIDEXPRG"] = float("nan")
    f["BPQ020"] = 2.
    f["BPQ040A"] = f["BPQ050A"] = float("nan")
    f["SMQ020"] = 2.
    f["SMQ040"] = float("nan")
    for i in range(1, 5):
        f[f"BPXSY{i}"] = float("nan")
        f[f"BPXDI{i}"] = float("nan")
    f["BPXSY1"] = [130., 120., 140., 130., 120.]
    f["BPXDI1"] = [70., 80., 90., 70., 78.]
    return f


def test_domains_and_spine(raw):
    f = derive(raw)
    assert len(f) == 5 and f["SEQN"].equals(raw["SEQN"])
    assert f["design_eligible"].tolist() == [True, True, True, False, True]
    assert f["primary_complete_case"].tolist() == [True, False, False, False, True]
    assert f["extended_complete_case"].tolist() == [True, False, False, False, False]
    assert f.loc[2, "primary_exclusion_reason"] == "missing_m2_covariates"
    assert f.loc[1, "primary_exclusion_reason"] == "age_below_20_or_unknown"
    assert f.loc[3, "primary_exclusion_reason"] == "not_design_eligible"
    assert f.loc[4, "age_topcoded"]
    assert f.loc[0, "pregnancy_status"] == "not_observed"
    r = summarize(f)
    assert r["primary_flow"][-1]["remaining"] == 2
    assert r["domains"]["design_eligible"]["n"] == 4


def test_bp_pairs_and_zero_sensitivity(raw):
    raw.loc[0, ["BPXSY2", "BPXDI2"]] = [120., 0.]
    raw.loc[0, ["BPXSY3", "BPXDI3"]] = [80., 100.]
    raw.loc[0, "BPXSY4"] = 140.
    p = pressure(raw)
    assert p.loc[0, "n_pairs"] == 1
    assert p.loc[0, "zero_dbp_pairs"] == 1
    assert p.loc[0, "invalid_pairs"] == 1
    assert p.loc[0, "partial_pairs"] == 1
    z = pressure(raw, allow_zero_diastolic=True)
    assert z.loc[0, "n_pairs"] == 2
    assert z.loc[0, "mean_sbp"] == 125
    assert z.loc[0, "mean_dbp"] == 35


def test_fourth_attempt_and_benchmark(raw):
    raw.loc[0, ["BPXSY4", "BPXDI4"]] = [150., 90.]
    assert pressure(raw).loc[0, "mean_sbp"] == 140
    assert pressure(raw, 3).loc[0, "mean_sbp"] == 130


def test_hypertension_strict_unknown_and_thresholds(raw):
    p = pressure(raw)
    med = pd.Series([0., 0., 0., float("nan"), 1.])
    assert hypertension(p, med, 130, 80).iloc[[0, 1, 2, 4]].tolist() == [1, 1, 1, 1]
    assert pd.isna(hypertension(p, med, 130, 80)[3])
    assert hypertension(p, med, 140, 90).iloc[[0, 1, 2, 4]].tolist() == [0, 0, 1, 1]
    p.loc[4, "n_pairs"] = 0
    assert pd.isna(hypertension(p, med, 130, 80)[4])


def test_medication_only_and_missing_order(raw):
    raw.loc[0, ["BPQ020", "BPQ040A", "BPQ050A"]] = [1., 1., 1.]
    raw.loc[0, ["BPXSY1", "BPXDI1"]] = float("nan")
    f = derive(raw)
    assert f.loc[0, "medication_only_positive"]
    assert not f.loc[0, "outcome_domain"]
    assert f.loc[0, "primary_exclusion_reason"] == "no_valid_positive_bp_pair"


def test_known_pregnancy_sensitivity(raw):
    raw.loc[0, "RIDEXPRG"] = 1.
    f = derive(raw)
    assert f.loc[0, "primary_complete_case"]
    assert not f.loc[0, "exclude_pregnancy_domain"]
    assert not f.loc[0, "benchmark_domain"]


def test_source_absent_not_negative(raw):
    raw.loc[0, "has_bpq_j"] = False
    raw.loc[0, "has_smq_j"] = False
    f = derive(raw)
    assert pd.isna(f.loc[0, "antihypertensive"])
    assert f.loc[0, "smoking"] == "unknown"


def test_codebook_gate_rejects_synthetic_counts(raw):
    with pytest.raises(CohortError, match="Codebook frequency mismatch"):
        validate_codebooks(derive(raw))


def test_cli_missing_input(tmp_path, capsys):
    config = Path(__file__).resolve().parents[1] / "configs" / "analysis.yaml"
    with pytest.raises(SystemExit) as exc:
        main(["cohort", "--config", str(config), "--input", str(tmp_path / "missing.csv")])
    assert exc.value.code == 2
    assert "error:" in capsys.readouterr().err
