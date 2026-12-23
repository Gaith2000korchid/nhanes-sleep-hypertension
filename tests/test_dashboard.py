"""Streamlit interaction, chart and aggregate-integrity tests."""

import shutil
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from nhanes_sleep.dashboard import (  # noqa: E402, I001
    PAGES,
    contrast_frame,
    forest_chart,
    load_snapshot,
    sleep_contrasts,
)

ROOT = Path("docs/evidence")


def app(page="Overview"):
    script = Path(__file__).resolve().parents[1] / "app.py"
    at = AppTest.from_file(str(script), default_timeout=30).run()
    if page != "Overview":
        at.sidebar.radio(key="view").set_value(page).run()
    assert not at.exception
    return at


def test_overview_metrics():
    at = app()
    values = {m.label: m.value for m in at.metric}
    assert values["Primary cohort"] == "4,315"
    assert values["Hypertension prevalence"] == "48.94%"
    assert values["Numerical audit"] == "PASS"


@pytest.mark.parametrize("page", PAGES[1:])
def test_all_pages_render(page):
    at = app(page)
    assert at.sidebar.radio(key="view").value == page
    assert not at.exception


def test_regression_residual_not_estimable():
    at = app("Regression")
    at.multiselect(key="models").set_value(["M3"]).run()
    at.radio(key="regression_df").set_value("Residual").run()
    assert not at.exception
    assert any("not estimable" in w.value for w in at.warning)
    assert not at.dataframe[0].value.estimable.any()


def test_descriptive_filters():
    at = app("Descriptive statistics")
    at.selectbox(key="descriptive_group").set_value("short").run()
    at.multiselect(key="characteristics").set_value(["age"]).run()
    assert not at.exception
    frame = at.dataframe[1].value
    assert len(frame) == 1 and frame.iloc[0].group == "short"
    assert frame.iloc[0].variable == "age"


def test_sensitivity_empty_and_single_variant():
    at = app("Sensitivity analyses")
    at.multiselect(key="variants").set_value([]).run()
    assert not at.exception
    assert any("Select at least" in x.value for x in at.info)
    at.multiselect(key="variants").set_value(["weekend"]).run()
    at.multiselect(key="sensitivity_groups").set_value(["long"]).run()
    assert not at.exception
    frame = at.dataframe[0].value
    assert len(frame) == 1 and frame.iloc[0].variant == "weekend"
    assert frame.iloc[0]["or"] == pytest.approx(1.320186, abs=1e-6)


def test_spline_display_range():
    at = app("Continuous sleep")
    at.slider(key="sleep_range").set_value((7., 9.)).run()
    assert not at.exception
    frame = at.dataframe[0].value
    assert len(frame) == 9
    assert frame.hours.min() == 7 and frame.hours.max() == 9


def test_snapshot_rejects_tampered_report(tmp_path):
    root = tmp_path/"evidence"
    shutil.copytree(ROOT, root)
    path = root/"phase9/report.html"
    path.write_bytes(path.read_bytes()+b"\n")
    with pytest.raises(ValueError, match="digest mismatch"):
        load_snapshot(root)


def test_snapshot_rejects_changed_aggregate(tmp_path):
    root = tmp_path/"evidence"
    shutil.copytree(ROOT, root)
    path = root/"phase8/selection.csv"
    path.write_bytes(path.read_bytes()+b"\n")
    with pytest.raises(ValueError, match="differs"):
        load_snapshot(root)


def test_forest_chart_log_scale_and_missing_inference():
    data, _, _, _ = load_snapshot(ROOT)
    frame = sleep_contrasts(data["coef"])
    design = contrast_frame(frame, "model")
    residual = contrast_frame(frame, "model", residual=True)
    assert design.estimable.sum() == 10
    assert residual.estimable.sum() == 8
    assert not residual.loc[residual.model.eq("M3"), "estimable"].any()
    spec = forest_chart(design).to_dict()
    assert spec["layer"][1]["encoding"]["x"]["scale"]["type"] == "log"
