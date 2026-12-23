"""Offline seed boundaries and trace integrity, using only synthetic files."""

import csv
import importlib.util
from pathlib import Path

import pytest

from nhanes_sleep.cache_guard import validate_seed
from nhanes_sleep.sources import SOURCES

SPEC = importlib.util.spec_from_file_location(
    "trace_validator", Path(__file__).resolve().parents[1] / "packaging/verify_trace.py"
)
TRACE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TRACE)


@pytest.fixture
def seed(tmp_path):
    for source in SOURCES:
        (tmp_path / source.filename).write_bytes(b"synthetic")
        (tmp_path / f"{source.name}.metadata.json").write_text("{}")
    return tmp_path


def test_seed_layout(seed):
    assert validate_seed(seed) == 12


@pytest.mark.parametrize("kind", ["missing", "extra", "symlink", "directory"])
def test_bad_seed_layout(seed, kind):
    target = seed / SOURCES[0].filename
    if kind == "missing":
        target.unlink()
    elif kind == "extra":
        (seed / "extra.txt").write_text("synthetic")
    elif kind == "symlink":
        target.unlink()
        target.symlink_to(seed / SOURCES[1].filename)
    else:
        target.unlink()
        target.mkdir()
    with pytest.raises(ValueError, match="Offline seed"):
        validate_seed(seed)


def make_trace(path, status, mutation=None):
    rows = [
        {"name": name, "hash": f"ab/{i:06x}", "status": status, "exit": "0",
         "container": "nhanes-sleep:test"}
        for i, name in enumerate(sorted(TRACE.EXPECTED))
    ]
    if mutation:
        mutation(rows)
    with path.open("w") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def test_trace_reuse(tmp_path):
    first, resumed = tmp_path / "first.tsv", tmp_path / "resume.tsv"
    make_trace(first, "COMPLETED")
    make_trace(resumed, "CACHED")
    assert len(TRACE.verify_resume(first, resumed)["cached"]) == 8


@pytest.mark.parametrize("field,value", [
    ("hash", "ab/ffffff"), ("container", "other:image"),
    ("status", "COMPLETED"), ("name", "unexpected"),
])
def test_trace_rejects_changed_task(tmp_path, field, value):
    first, resumed = tmp_path / "first.tsv", tmp_path / "resume.tsv"
    make_trace(first, "COMPLETED")
    make_trace(resumed, "CACHED", lambda rows: rows[0].update({field: value}))
    with pytest.raises(ValueError):
        TRACE.verify_resume(first, resumed)


def test_trace_rejects_nonzero_exit(tmp_path):
    path = tmp_path / "first.tsv"
    make_trace(path, "COMPLETED", lambda rows: rows[0].update(exit="1"))
    with pytest.raises(ValueError, match="nonzero"):
        TRACE.trace(path, "COMPLETED")
