"""Known-answer logistic point estimates and model matrix tests."""

import numpy as np
import pandas as pd
import pytest

from nhanes_sleep.regression import irls, matrix


def test_intercept_only():
    x = np.ones((4, 1))
    y = np.array([0., 0., 1., 1.])
    w = np.array([1., 1., 2., 2.])
    assert irls(x, y, w)[0] == pytest.approx(np.log(2))


def test_binary_group():
    x = np.array([[1., 0.]]*4 + [[1., 1.]]*4)
    y = np.array([0., 0., 0., 1., 0., 1., 1., 1.])
    b = irls(x, y, np.ones(8))
    assert b[0] == pytest.approx(-np.log(3))
    assert b[1] == pytest.approx(np.log(9))


def test_weight_scale_invariance():
    x = np.ones((4, 1))
    y = np.array([0., 0., 1., 1.])
    w = np.array([1., 1., 2., 2.])
    np.testing.assert_allclose(irls(x, y, w), irls(x, y, w*100))


def test_reference_matrix():
    raw = pd.DataFrame({"sleep_weekday_category": ["reference", "short", "long"]})
    x = matrix(raw, "M0")
    assert x.iloc[0].tolist() == [1, 0, 0]
    assert x.iloc[1].tolist() == [1, 1, 0]
    assert x.iloc[2].tolist() == [1, 0, 1]
