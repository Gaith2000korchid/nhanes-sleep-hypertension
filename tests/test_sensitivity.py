"""Known-answer and domain invariants for the phase 8 audit."""

import numpy as np
import pandas as pd
import pytest

from nhanes_sleep.sensitivity import VARIANTS, margin_figure, masks, psu_cov


def test_psu_joint_covariance():
    keys = np.array([[1, 1], [1, 2], [2, 1], [2, 2]])
    scores = np.array([[1., 2.], [0., 0.], [0., 1.], [1., 0.]])
    np.testing.assert_allclose(psu_cov(scores, keys), [[2., 1.], [1., 5.]])


def test_psu_singleton():
    with pytest.raises(ValueError, match="Singleton"):
        psu_cov(np.ones((2, 1)), np.array([[1, 1], [2, 1]]))


def test_variant_domains():
    raw = pd.DataFrame({
        "primary_complete_case": [True, True, False],
        "hypertension_first3": [1., float("nan"), 0.],
        "weekend_complete_case": [True, False, True],
        "two_pair_domain": [True, False, False],
        "zero_inclusive_domain": [True, True, True],
        "exclude_pregnancy_domain": [True, False, False],
        "m0_available": [True, True, True],
        "m1_available": [True, True, True],
        "extended_complete_case": [True, False, False],
    })
    result = masks(raw)
    assert tuple(result) == VARIANTS
    assert result["weekday_common"].equals(result["weekend_common"])
    assert result["first_three"].tolist() == [True, False, False]
    assert result["zero_diastolic_common"].equals(raw.primary_complete_case)
    assert result["M2_extended"].equals(result["M3_extended"])


def test_margin_figure_uses_prevalence_not_differences():
    frame = pd.DataFrame({
        "kind": ["prevalence", "prevalence", "difference"],
        "group": ["reference", "short", "short"],
        "estimate": [.5, .4, -.1],
        "lower": [.45, .35, -.15],
        "upper": [.55, .45, -.05],
    })
    svg = margin_figure(frame)
    assert "50.0%" in svg and "40.0%" in svg
    assert "-10.0%" not in svg
    assert svg.count("<circle") == 2
