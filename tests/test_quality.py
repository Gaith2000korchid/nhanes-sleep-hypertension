"""Known-answer joins, input integrity, missingness and deterministic QC evidence."""

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest

from nhanes_sleep import quality
from nhanes_sleep.cli import main
from nhanes_sleep.cohort import derive, summarize
from nhanes_sleep.quality import QualityError, merge_sources, run_quality
from nhanes_sleep.sources import SOURCES

# Same schema as production, but only three invented respondents.
KEYS = {
    "DEMO_J": [3, 1, 2],
    "SLQ_J": [1, 3],
    "BPX_J": [1, 2],
    "BPQ_J": [1, 3],
    "BMX_J": [1, 2],
    "SMQ_J": [1, 2, 3],
}
SMALL = tuple(replace(s, expected_rows=len(KEYS[s.name])) for s in SOURCES)


@pytest.fixture
def frames():
    result = {
        s.name: pd.DataFrame({
            col: [float(k) for k in KEYS[s.name]] if col == "SEQN"
            else [1.0] * len(KEYS[s.name])
            for col in s.required_columns
        })
        for s in SMALL
    }
    result["DEMO_J"]["RIDAGEYR"] = [17.0, 30.0, 65.0]
    result["DEMO_J"]["RIDSTATR"] = [1.0, 2.0, 2.0]
    result["DEMO_J"]["WTMEC2YR"] = [0.0, 1200.5, 800.25]
    result["SLQ_J"]["SLD012"] = [float("nan"), 7.5]
    result["BPQ_J"]["BPQ050A"] = [9.0, float("nan")]
    return result


def test_known_answer_join(frames):
    merged, report = merge_sources(frames, SMALL)
    assert merged["SEQN"].tolist() == [1, 2, 3]
    assert merged.shape == (3, 32)
    assert merged["has_slq_j"].tolist() == [True, False, True]
    assert merged["has_bpx_j"].tolist() == [True, True, False]
    assert merged["has_smq_j"].tolist() == [True, True, True]
    assert report["merge"]["all_sources_present"] == 1
    assert report["merge"]["lost_demographic_rows"] == 0
    assert report["merge"]["unique_seqn"] == 3
    assert all(r["decoded_values_preserved"] for r in report["sources"])


def test_missingness_separates_absent_and_blank(frames):
    merged, report = merge_sources(frames, SMALL)
    row = next(r for r in report["missingness"] if r["variable"] == "SLD012")
    assert row["source_absent"] == 1
    assert row["missing_when_present"] == 1
    assert row["nonmissing_when_present"] == 1
    assert row["missing_total"] == 2
    assert row["missing_fraction_when_present"] == 0.5
    assert merged.loc[0, "BPQ050A"] == 9.0  # no recoding in phase 3
    assert pd.isna(merged.loc[1, "SLD012"])


def test_raw_diagnostics_no_filter(frames):
    merged, report = merge_sources(frames, SMALL)
    d = report["raw_diagnostics"]
    assert d["age_20_or_more_raw"] == 2
    assert d["interview_only_raw"] == 1
    assert d["examined_raw"] == 2
    assert d["examined_positive_weight_nonmissing_design_ids"] == 2
    assert d["exam_file_coverage"]["BPX_J"] == {
        "present_not_examined": 0, "examined_not_present": 0,
    }
    assert len(merged) == 3


def test_order_independent_and_no_mutation(frames):
    copies = {name: frame.copy(deep=True) for name, frame in frames.items()}
    a, r1 = merge_sources(frames, SMALL)
    b, r2 = merge_sources({k: v.iloc[::-1] for k, v in frames.items()}, SMALL)
    pd.testing.assert_frame_equal(a, b, check_exact=True)
    assert r1 == r2
    for name in frames:
        pd.testing.assert_frame_equal(frames[name], copies[name])


@pytest.mark.parametrize("bad", [0.0, -1.0, 1.5, float("nan"), float("inf"), 2.0**53])
def test_bad_keys(frames, bad):
    frames["SLQ_J"].loc[0, "SEQN"] = bad
    with pytest.raises(QualityError, match="SEQN"):
        merge_sources(frames, SMALL)


def test_duplicate_keys(frames):
    frames["SLQ_J"]["SEQN"] = [1.0, 1.0]
    with pytest.raises(QualityError, match="duplicate SEQN"):
        merge_sources(frames, SMALL)


def test_orphan_keys(frames):
    frames["SLQ_J"]["SEQN"] = [1.0, 99.0]
    with pytest.raises(QualityError, match="outside DEMO_J"):
        merge_sources(frames, SMALL)


def test_source_set(frames):
    del frames["SMQ_J"]
    with pytest.raises(QualityError, match="Source set mismatch"):
        merge_sources(frames, SMALL)


def test_wrong_spine(frames):
    with pytest.raises(QualityError, match="demographic spine"):
        merge_sources(frames, SMALL[::-1])


def test_missing_column(frames):
    frames["SLQ_J"] = frames["SLQ_J"].drop(columns="SLD012")
    with pytest.raises(QualityError, match="missing columns"):
        merge_sources(frames, SMALL)


def test_duplicate_column(frames):
    frame = frames["SLQ_J"]
    frames["SLQ_J"] = pd.concat([frame, frame[["SLD012"]]], axis=1)
    with pytest.raises(QualityError, match="duplicate columns"):
        merge_sources(frames, SMALL)


def test_wrong_row_count(frames):
    frames["SLQ_J"] = frames["SLQ_J"].iloc[:1]
    with pytest.raises(QualityError, match="unexpected row count"):
        merge_sources(frames, SMALL)


def test_wrong_numeric_type(frames):
    frames["SLQ_J"]["SLD012"] = ["bad", "7.5"]
    with pytest.raises(QualityError, match="nonnumeric"):
        merge_sources(frames, SMALL)


def test_infinite_nonkey(frames):
    frames["SLQ_J"]["SLD012"] = [float("inf"), 7.5]
    with pytest.raises(QualityError, match="nonfinite"):
        merge_sources(frames, SMALL)


def test_column_collision(frames):
    frames["SLQ_J"]["RIDAGEYR"] = 20.0
    altered = tuple(
        replace(s, required_columns=(*s.required_columns, "RIDAGEYR"))
        if s.name == "SLQ_J" else s for s in SMALL
    )
    with pytest.raises(QualityError, match="column collision"):
        merge_sources(frames, altered)


@pytest.fixture
def frozen_inputs(tmp_path, frames, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    entries = []
    for source in SMALL:
        data = source.name.encode()
        (raw / source.filename).write_bytes(data)
        entries.append({
            "dataset": source.name, "source_url": source.url,
            "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            "rows": source.expected_rows, "column_names": list(frames[source.name].columns),
        })
    reference = tmp_path / "reference.json"
    reference.write_text(json.dumps({"cycle": "2017-2018", "manifest_version": 1,
                                     "datasets": entries}), encoding="utf-8")
    monkeypatch.setattr(quality, "read_xpt", lambda path, source: frames[source.name].copy())
    return raw, reference


def test_run_and_deterministic_outputs(tmp_path, frozen_inputs):
    raw, reference = frozen_inputs
    output, report, md = (tmp_path / n for n in ("merged.csv", "qc.json", "qc.md"))
    result = run_quality(raw, reference, output, report, md, sources=SMALL)
    assert result["rows"] == 3 and result["columns"] == 32
    first = [p.read_bytes() for p in (output, report, md)]
    data = json.loads(first[1])
    assert data["output"]["exact_roundtrip"]
    assert data["output"]["sha256"] == hashlib.sha256(first[0]).hexdigest()
    assert "Source coverage" in md.read_text()
    assert "SEQN" not in data["missingness"][0].values()
    run_quality(raw, reference, output, report, md, sources=SMALL)
    assert first == [p.read_bytes() for p in (output, report, md)]


def test_reference_mismatch_preserves_outputs(tmp_path, frozen_inputs):
    raw, reference = frozen_inputs
    output, report, md = (tmp_path / n for n in ("merged.csv", "qc.json", "qc.md"))
    run_quality(raw, reference, output, report, md, sources=SMALL)
    before = [p.read_bytes() for p in (output, report, md)]
    (raw / "DEMO_J.xpt").write_bytes(b"wrong")
    with pytest.raises(QualityError, match="frozen source mismatch"):
        run_quality(raw, reference, output, report, md, sources=SMALL)
    assert before == [p.read_bytes() for p in (output, report, md)]


def test_reference_schema_mismatch(frozen_inputs):
    raw, reference = frozen_inputs
    data = json.loads(reference.read_text())
    data["datasets"][0]["column_names"] = ["SEQN"]
    reference.write_text(json.dumps(data))
    with pytest.raises(QualityError, match="frozen schema mismatch"):
        quality.load_verified_sources(raw, reference, SMALL)


def test_invalid_output_paths(tmp_path, frozen_inputs):
    raw, reference = frozen_inputs
    with pytest.raises(QualityError, match="overwrite raw"):
        run_quality(raw, reference, raw / "out.csv", tmp_path / "qc.json",
                    tmp_path / "qc.md", sources=SMALL)
    with pytest.raises(QualityError, match="distinct"):
        run_quality(raw, reference, reference, tmp_path / "qc.json",
                    tmp_path / "qc.md", sources=SMALL)


def test_cli_missing_raw_fails(tmp_path, capsys):
    config = Path(__file__).resolve().parents[1] / "configs" / "analysis.yaml"
    reference = config.parents[1] / "docs" / "evidence" / "nhanes_2017_2018_manifest.json"
    with pytest.raises(SystemExit) as exc:
        main(["quality", "--config", str(config), "--reference-manifest", str(reference),
              "--raw-dir", str(tmp_path / "absent"), "--output", str(tmp_path / "out.csv"),
              "--report", str(tmp_path / "qc.json"), "--markdown", str(tmp_path / "qc.md")])
    assert exc.value.code == 2
    assert "error:" in capsys.readouterr().err


def test_exact_xpt_zero_artifact_is_audited(frames):
    artifact = quality.XPT_ZERO_ARTIFACT
    frames["DEMO_J"].loc[0, "WTMEC2YR"] = artifact
    frames["BPX_J"].loc[0, "BPXDI1"] = artifact
    frames["BPX_J"].loc[1, "BPXDI1"] = 1e-70
    merged, report = merge_sources(frames, SMALL)
    assert merged.loc[2, "WTMEC2YR"] == 0.0
    assert merged.loc[0, "BPXDI1"] == 0.0
    assert merged.loc[1, "BPXDI1"] == 1e-70
    assert frames["DEMO_J"].loc[0, "WTMEC2YR"] == artifact
    assert report["xpt_zero_corrections"]["DEMO_J"] == {"WTMEC2YR": 1}
    assert report["xpt_zero_corrections"]["BPX_J"] == {"BPXDI1": 1}
    assert report["raw_diagnostics"]["mec_weight_zero"] == 1
    assert report["raw_diagnostics"]["interview_only_nonzero_or_missing_weight"] == 0


def test_frozen_codebook_mismatch_is_rejected(frames):
    _, report = merge_sources(frames, SMALL)
    with pytest.raises(QualityError, match="codebook mismatch"):
        quality._validate_frozen_diagnostics(report)

def test_synthetic_merge_to_cohort_integration(frames):
    """Known-answer join-to-derivation flow; no real records or production count bypass."""
    frames["DEMO_J"]["SDMVPSU"] = [1., 1., 2.]
    frames["DEMO_J"]["RIDEXPRG"] = float("nan")
    frames["SLQ_J"]["SLD012"] = [6.5, 8.]
    frames["SLQ_J"]["SLD013"] = [8., 8.]
    frames["BPQ_J"]["BPQ020"] = 2.
    frames["BPQ_J"]["BPQ040A"] = float("nan")
    frames["BPQ_J"]["BPQ050A"] = float("nan")
    frames["SMQ_J"]["SMQ020"] = 2.
    frames["SMQ_J"]["SMQ040"] = float("nan")
    frames["BMX_J"]["BMXBMI"] = 25.
    for i in range(1, 5):
        frames["BPX_J"][f"BPXSY{i}"] = float("nan")
        frames["BPX_J"][f"BPXDI{i}"] = float("nan")
    frames["BPX_J"]["BPXSY1"] = [130., 120.]
    frames["BPX_J"]["BPXDI1"] = [70., 70.]
    merged, qc = merge_sources(frames, SMALL)
    cohort = derive(merged)
    summary = summarize(cohort)
    assert qc["merge"]["unique_seqn"] == summary["rows_retained"] == 3
    assert cohort["SEQN"].tolist() == [1, 2, 3]
    assert cohort["primary_complete_case"].tolist() == [True, False, False]
    assert cohort.loc[0, "hypertension_130_80"] == 1
    assert cohort.loc[0, "sleep_weekday_category"] == "short"
    assert summary["domains"]["primary_complete_case"]["n"] == 1
