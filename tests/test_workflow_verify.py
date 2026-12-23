"""Packaging publication guards and tolerant numerical replay."""

import shutil
from pathlib import Path

import pytest

from nhanes_sleep.reporting import generate
from nhanes_sleep.workflow_verify import PUBLISH_FILES, compare_csv, verify, verify_files


def test_replay_roundoff_and_changed_estimate(tmp_path):
    a, b = tmp_path/"a.csv", tmp_path/"b.csv"
    a.write_text("model,n,estimate\nM2,4315,0.123456789\n")
    b.write_text("model,n,estimate\nM2,4315,0.1234567890001\n")
    assert compare_csv(a,b)["max_abs_numeric_difference"] < 1e-10
    b.write_text("model,n,estimate\nM2,4315,0.13\n")
    with pytest.raises(AssertionError):
        compare_csv(a,b)


def test_replay_counts_and_labels_exact(tmp_path):
    a, b = tmp_path/"a.csv", tmp_path/"b.csv"
    a.write_text("model,n,estimate\nM2,4315,0.1\n")
    b.write_text("model,n,estimate\nM2,4316,0.1\n")
    with pytest.raises(AssertionError):
        compare_csv(a,b)
    b.write_text("model,n,estimate\nM3,4315,0.1\n")
    with pytest.raises(AssertionError):
        compare_csv(a,b)


def test_publication_allowlist(tmp_path):
    for folder, names in PUBLISH_FILES.items():
        directory = tmp_path/folder
        directory.mkdir()
        for name in names:
            (directory/name).write_text("test")
    assert verify_files(tmp_path) == sum(map(len,PUBLISH_FILES.values()))
    (tmp_path/"cohort.csv").write_text("unexpected")
    with pytest.raises(ValueError,match="publication"):
        verify_files(tmp_path)


def test_publication_rejects_symlink(tmp_path):
    for folder,names in PUBLISH_FILES.items():
        directory = tmp_path/folder
        directory.mkdir()
        for name in names:
            (directory/name).write_text("test")
    path = tmp_path/"report/report.html"
    path.unlink()
    path.symlink_to(tmp_path/"report/report_manifest.json")
    with pytest.raises(ValueError,match="linked"):
        verify_files(tmp_path)


@pytest.fixture
def live_publication(tmp_path):
    reference = Path("docs/evidence")
    root = tmp_path / "publication"
    (root / "qc").mkdir(parents=True)
    for old, new in [
        ("nhanes_2017_2018_manifest.json", "source_manifest.json"),
        ("phase3_data_quality.json", "data_quality.json"),
        ("phase3_data_quality.md", "data_quality.md"),
        ("phase4_cohort.json", "cohort.json"),
        ("phase4_cohort.md", "cohort.md"),
    ]:
        shutil.copyfile(reference / old, root / "qc" / new)
    for old, new in [
        ("phase5", "descriptive"), ("phase6", "regression"),
        ("phase7", "statistical_audit"), ("phase8", "sensitivity"),
    ]:
        shutil.copytree(reference / old, root / new)
    generate(root, root / "report", live=True)
    return root, reference


def test_complete_aggregate_verification(live_publication):
    root, reference = live_publication
    result = verify(root, reference)
    assert result["status"] == "pass"
    assert result["publication_files"] == 38
    assert len(result["aggregate_csv_comparisons"]) == 14
    assert all(v["max_abs_numeric_difference"] == 0
               for v in result["aggregate_csv_comparisons"].values())


def test_complete_verifier_rejects_tampered_html(live_publication):
    root, reference = live_publication
    report = root / "report/report.html"
    report.write_bytes(report.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Report manifest mismatch"):
        verify(root, reference)


def test_missing_publication_file(live_publication):
    root, reference = live_publication
    (root / "qc/cohort.md").unlink()
    with pytest.raises(ValueError, match="publication"):
        verify(root, reference)


def test_csv_schema_mismatch(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    a.write_text("model,n\nM2,4315\n")
    b.write_text("model,count\nM2,4315\n")
    with pytest.raises(ValueError, match="CSV schema mismatch"):
        compare_csv(a, b)
