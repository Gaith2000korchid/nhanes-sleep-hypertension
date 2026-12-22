"""Known-answer Python Taylor linearization and independent-check tests."""

import math

import pandas as pd
import pytest

from nhanes_sleep.descriptive import (
    DescriptiveError,
    ratio,
    standardized,
    taylor_se,
    verify,
)


@pytest.fixture
def design():
    return pd.DataFrame({
        "WTMEC2YR": [1., 1., 1., 1.],
        "SDMVSTRA": [1, 1, 2, 2],
        "SDMVPSU": [1, 2, 1, 2],
        "hypertension_130_80": [0., 1., 0., 1.],
        "primary_complete_case": [True]*4,
    })


def test_taylor_known_answer(design):
    y = design["hypertension_130_80"]
    p, se, n, _ = ratio(design, design["primary_complete_case"], y)
    assert p == .5 and n == 4
    assert se == pytest.approx(math.sqrt(.125))


def test_domain_keeps_zero_contributions(design):
    p, se, n, u = ratio(
        design, pd.Series([True, True, True, False]), design["hypertension_130_80"],
    )
    assert p == pytest.approx(1/3)
    assert n == 3 and u.iloc[3] == 0
    assert se == pytest.approx(taylor_se(design, u))


def test_singleton_fails(design):
    with pytest.raises(DescriptiveError, match="Singleton"):
        taylor_se(design.iloc[:3], pd.Series([0., 1., 2.]))


def test_standardized_known_answer(design):
    raw = pd.concat([design.assign(age=a) for a in [25, 45, 70]], ignore_index=True)
    p, se, n = standardized(raw, raw["primary_complete_case"], raw["hypertension_130_80"])
    assert p == pytest.approx(.5)
    assert se == pytest.approx(math.sqrt(.125))
    assert n == 12


def test_independent_comparison(design):
    row = pd.DataFrame([{
        "section": "prevalence", "group": "overall", "variable": "hypertension_130_80",
        "level": "", "kind": "proportion", "n": 4, "missing": 0, "flag": "ok",
        "estimate": .5, "se": math.sqrt(.125), "lower": .01, "upper": .99,
    }])
    assert verify(design, row)["verified_estimates"] == 1
    row.loc[0, "se"] = .01
    with pytest.raises(DescriptiveError, match="discrepancy"):
        verify(design, row)
