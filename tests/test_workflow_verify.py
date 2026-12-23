"""Packaging publication guards and tolerant numerical replay."""

import pytest

from nhanes_sleep.workflow_verify import PUBLISH_FILES, compare_csv, verify_files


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
