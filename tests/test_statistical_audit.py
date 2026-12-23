"""Known-answer inference and design variance checks."""

import numpy as np
import pandas as pd
import pytest

from nhanes_sleep.statistical_audit import (
    compare,
    compare_replay,
    critical,
    f_p,
    glm_iteration,
    ibeta,
    inference,
    natural,
    sandwich,
    t_p,
)


def test_t_and_f_known_values():
    assert critical(15) == pytest.approx(2.131449545559323,abs=1e-9)
    assert critical(1) == pytest.approx(12.7062047364321,abs=1e-8)
    assert t_p(1,1) == pytest.approx(.5)
    assert f_p(1,2,2) == pytest.approx(.5)
    assert ibeta(2,2,.25) == pytest.approx(.15625)


def test_intercept_sandwich():
    x = np.ones((4,1))
    y = np.array([0.,1.,0.,1.])
    w = np.ones(4)
    keys = np.array([[1,1],[1,2],[2,1],[2,2]])
    mask = np.ones(4,dtype=bool)
    # H=1, PSU score pairs (-.5,.5) in each stratum, meat=2.
    V = sandwich(x,y,w,np.array([0.]),keys,mask)
    np.testing.assert_allclose(V,[[2.]])
    np.testing.assert_allclose(sandwich(x,y,w*100,np.array([0.]),keys,mask),V)


def test_outside_domain_zero_psu():
    keys = np.array([[1,1],[1,2],[2,1],[2,2]])
    mask = np.array([True,False,True,True])
    x = np.ones((3,1))
    y = np.array([0.,0.,1.])
    b = np.array([np.log(.5)])
    # H=2/3; squared PSU score differences: 1/9+1.
    np.testing.assert_allclose(sandwich(x,y,np.ones(3),b,keys,mask),[[2.5]])


def test_singleton_rejected():
    with pytest.raises(ValueError,match="Singleton"):
        sandwich(np.ones((2,1)),np.array([0.,1.]),np.ones(2),np.array([0.]),
                 np.array([[1,1],[2,1]]),np.ones(2,dtype=bool))


def test_natural_linear_tails():
    knots = (3,7,8,13.5)
    x = natural([1,2,3,13.5,14.5,15.5],knots)
    np.testing.assert_allclose(x[2]-2*x[1]+x[0],0,atol=1e-12)
    np.testing.assert_allclose(x[5]-2*x[4]+x[3],0,atol=1e-12)


def test_reference_and_failed_comparison():
    values = inference([0.],[0.],15)
    np.testing.assert_allclose(values[0,:5],[0,0,1,1,1])
    assert np.isnan(values[0,5])
    with pytest.raises(AssertionError):
        compare("changed covariance",[.1],[.2])


def test_replay_roundoff_and_changed_values(tmp_path):
    old = tmp_path/"old"
    new = tmp_path/"new"
    old.mkdir()
    new.mkdir()
    names = ("coefficients.csv","diagnostics.csv","joint.csv","spline.csv","spline_info.csv")
    for name in names:
        pd.DataFrame({"model":["M2"],"n":[10],"value":[.123]}).to_csv(old/name,index=False)
        pd.DataFrame({"model":["M2"],"n":[10],"value":[.123+1e-13]}).to_csv(new/name,index=False)
    assert max(compare_replay(old,new).values()) < 1e-10
    pd.DataFrame({"model":["M2"],"n":[10],"value":[.124]}).to_csv(new/names[0],index=False)
    with pytest.raises(AssertionError):
        compare_replay(old,new)


def test_glm_iteration_known_answer():
    x = np.ones((4,1))
    y = np.array([0.,0.,1.,1.])
    w = np.array([1.,1.,2.,2.])
    b,previous,iterations = glm_iteration(x,y,w)
    assert b[0] == pytest.approx(np.log(2),abs=1e-8)
    assert np.all((previous>0)&(previous<1))
    assert 1<iterations<10
