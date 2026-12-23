"""Report validation, escaping, completeness and deterministic offline generation."""

import base64
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path

import pytest

from nhanes_sleep.reporting import INPUTS, TITLES, figure, generate, load, table, validate


class ReportParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "section":
            self.ids.append(values["id"])
        if tag == "img":
            assert values["alt"]
            self.images.append(values["src"])


def test_report_replay_and_embedded_figures(tmp_path):
    root = Path("docs/evidence")
    first = generate(root,tmp_path/"a")
    second = generate(root,tmp_path/"b")
    assert first == second
    report = (tmp_path/"a/report.html").read_bytes()
    assert report == (tmp_path/"b/report.html").read_bytes()
    assert hashlib.sha256(report).hexdigest() == first["report_sha256"]
    assert len(first["inputs"]) == len(INPUTS)
    parser = ReportParser()
    parser.feed(report.decode())
    assert parser.ids == list(TITLES)
    assert len(parser.images) == 6
    expected = ["prevalence","benchmark","forest","spline","sens_forest","margin_fig"]
    for image,key in zip(parser.images,expected,strict=True):
        assert base64.b64decode(image.split(",",1)[1]) == (root/INPUTS[key][0]).read_bytes()
    assert b"0.997" in report and b"1.153" in report
    assert b"48.94" in report and b"0.4411" in report
    assert b"Not estimable" in report and b"617" in report


def test_reject_failed_audit():
    d,_ = load(Path("docs/evidence"))
    d["audit"]["status"] = "fail"
    with pytest.raises(ValueError,match="not passed"):
        validate(d)


def test_reject_changed_primary():
    d,_ = load(Path("docs/evidence"))
    d["sensitivity"].loc[d["sensitivity"].variant.eq("primary"),"or"] *= 1.01
    with pytest.raises(ValueError,match="disagree"):
        validate(d)


def test_escape_and_svg_rejection():
    assert "&lt;script&gt;" in table("Test",["Column"],[["<script>"]])
    with pytest.raises(ValueError,match="SVG"):
        figure(b"<svg ><script></script></svg>","alt","caption")


def test_manifest_matches_sources(tmp_path):
    root = Path("docs/evidence")
    generate(root,tmp_path)
    manifest = json.loads((tmp_path/"report_manifest.json").read_text())
    for name,digest in manifest["inputs"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest
