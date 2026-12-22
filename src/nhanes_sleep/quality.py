"""Verify the frozen sources, join by SEQN and publish aggregate quality evidence."""

import hashlib
import io
import math
from pathlib import Path

import pandas as pd

from nhanes_sleep.ingestion import MAX_BYTES, _atomic_write, _json_bytes, _read_json, read_xpt
from nhanes_sleep.sources import CYCLE, SOURCES, Source


# pandas XPORT decoder can represent a SAS zero as exactly 2**-260.
# For these codebook-defined NHANES variables it is not a legitimate value.
XPT_ZERO_ARTIFACT = 2.0**-260


class QualityError(RuntimeError):
    """The data cannot safely pass the phase 3 quality gate."""


def presence_column(source: Source) -> str:
    return f"has_{source.name.lower()}"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_verified_sources(
    raw_dir: Path, reference: Path, sources: tuple[Source, ...] = SOURCES,
) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    """Read only inputs matching the versioned source snapshot; no network calls."""
    manifest = _read_json(reference)
    if manifest.get("cycle") != CYCLE or manifest.get("manifest_version") != 1:
        raise QualityError("Incompatible reference manifest")
    entries = manifest.get("datasets")
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise QualityError("Invalid reference entries")
    if not all(isinstance(e.get("dataset"), str) for e in entries):
        raise QualityError("Invalid reference dataset name")
    by_name = {e["dataset"]: e for e in entries}
    if len(by_name) != len(entries) or set(by_name) != {s.name for s in sources}:
        raise QualityError("Reference source set mismatch")
    frames, hashes = {}, {}
    for source in sources:
        path = raw_dir / source.filename
        entry = by_name[source.name]
        if path.stat().st_size > MAX_BYTES:
            raise QualityError(f"{source.name}: file exceeds size limit")
        data = path.read_bytes()
        digest = _sha(data)
        if (
            entry.get("sha256") != digest
            or entry.get("bytes") != len(data)
            or entry.get("source_url") != source.url
            or entry.get("rows") != source.expected_rows
        ):
            raise QualityError(f"{source.name}: frozen source mismatch")
        frame = read_xpt(path, source)
        if list(frame.columns) != entry.get("column_names"):
            raise QualityError(f"{source.name}: frozen schema mismatch")
        if _sha(path.read_bytes()) != digest:
            raise QualityError(f"{source.name}: source changed during reading")
        frames[source.name] = frame
        hashes[source.name] = digest
    return frames, hashes


def _project(frame: pd.DataFrame, source: Source) -> tuple[pd.DataFrame, dict[str, int]]:
    """Select protocol variables and correct the documented XPT zero artifact."""
    if not frame.columns.is_unique:
        raise QualityError(f"{source.name}: duplicate columns")
    missing = set(source.required_columns) - set(frame.columns)
    if missing:
        raise QualityError(f"{source.name}: missing columns {sorted(missing)}")
    if len(frame) != source.expected_rows:
        raise QualityError(f"{source.name}: unexpected row count")
    result = frame.loc[:, list(source.required_columns)].copy()
    zero_corrections = {}
    for name in result:
        values = result[name]
        if (
            not pd.api.types.is_numeric_dtype(values)
            or pd.api.types.is_bool_dtype(values)
            or pd.api.types.is_complex_dtype(values)
        ):
            raise QualityError(f"{source.name}: nonnumeric column {name}")
        values = values.astype("float64")
        if not values.dropna().map(math.isfinite).all():
            raise QualityError(f"{source.name}: nonfinite column {name}")
        # Correct the exact decoder artifact only; no tolerance-based rounding.
        if name != "SEQN":
            mask = values.eq(XPT_ZERO_ARTIFACT)
            count = int(mask.sum())
            if count:
                zero_corrections[name] = count
                values = values.mask(mask, 0.0)
        result[name] = values
    key = result["SEQN"]
    if (
        key.isna().any()
        or not key.gt(0).all()
        or not key.le(2**53 - 1).all()
        or not key.mod(1).eq(0).all()
    ):
        raise QualityError(f"{source.name}: invalid SEQN")
    result["SEQN"] = key.astype("int64")
    if result["SEQN"].duplicated().any():
        raise QualityError(f"{source.name}: duplicate SEQN")
    return result, zero_corrections


def _count(mask: pd.Series) -> int:
    return int(mask.sum())


def _diagnostics(merged: pd.DataFrame, sources: tuple[Source, ...]) -> dict:
    """Report raw design/eligibility signals, not an analytic cohort."""
    age = merged["RIDAGEYR"]
    examined = merged["RIDSTATR"].eq(2)
    interview_only = merged["RIDSTATR"].eq(1)
    weight = merged["WTMEC2YR"]
    eligible = (
        examined & merged["WTMEC2YR"].gt(0)
        & merged["SDMVSTRA"].notna() & merged["SDMVPSU"].notna()
    )
    exam_coverage = {}
    for source in sources[1:]:
        if source.name in {"BPX_J", "BMX_J"}:
            present = merged[presence_column(source)]
            exam_coverage[source.name] = {
                "present_not_examined": _count(present & ~examined),
                "examined_not_present": _count(examined & ~present),
            }
    return {
        "age_20_or_more_raw": _count(age.ge(20)),
        "age_missing": _count(age.isna()),
        "age_outside_documented_range": _count(age.notna() & ~age.between(0, 80)),
        "sex_missing_or_unexpected": _count(~merged["RIAGENDR"].isin([1, 2])),
        "interview_only_raw": _count(merged["RIDSTATR"].eq(1)),
        "examined_raw": _count(examined),
        "exam_status_missing_or_unexpected": _count(~merged["RIDSTATR"].isin([1, 2])),
        "mec_weight_missing": _count(merged["WTMEC2YR"].isna()),
        "mec_weight_zero_or_negative": _count(weight.le(0)),
        "mec_weight_zero": _count(weight.eq(0)),
        "mec_weight_negative": _count(weight.lt(0)),
        "interview_only_nonzero_or_missing_weight": _count(interview_only & ~weight.eq(0)),
        "examined_nonpositive_or_missing_weight": _count(examined & ~weight.gt(0)),
        "strata_count": int(merged["SDMVSTRA"].nunique()),
        "nested_stratum_psu_count": len(merged[["SDMVSTRA", "SDMVPSU"]].drop_duplicates()),
        "stratum_missing": _count(merged["SDMVSTRA"].isna()),
        "psu_missing": _count(merged["SDMVPSU"].isna()),
        "examined_positive_weight_nonmissing_design_ids": _count(eligible),
        "exam_file_coverage": exam_coverage,
    }


def merge_sources(
    frames: dict[str, pd.DataFrame], sources: tuple[Source, ...] = SOURCES,
) -> tuple[pd.DataFrame, dict]:
    """Strict one-to-one left joins from DEMO_J; retain every demographic record."""
    if not sources or sources[0].name != "DEMO_J":
        raise QualityError("DEMO_J must be the demographic spine")
    names = [s.name for s in sources]
    if len(set(names)) != len(names) or set(frames) != set(names):
        raise QualityError("Source set mismatch")
    projections = {s.name: _project(frames[s.name], s) for s in sources}
    projected = {name: pair[0] for name, pair in projections.items()}
    zero_corrections = {name: pair[1] for name, pair in projections.items()}
    demo = projected["DEMO_J"]
    spine_keys = set(demo["SEQN"])
    merged = demo.copy()
    coverage, missingness = [], []
    for source in sources:
        frame = projected[source.name]
        keys = set(frame["SEQN"])
        orphan_count = len(keys - spine_keys)
        if orphan_count:
            raise QualityError(f"{source.name}: {orphan_count} SEQN outside DEMO_J")
        if source.name == "DEMO_J":
            present = pd.Series(True, index=merged.index)
        else:
            flag = presence_column(source)
            overlap = (set(frame.columns) - {"SEQN"}) & set(merged.columns)
            if overlap or flag in merged or flag in frame:
                raise QualityError(f"{source.name}: unexpected column collision")
            merged = merged.merge(
                frame, on="SEQN", how="left", validate="one_to_one",
                sort=False, indicator=flag,
            )
            merged[flag] = merged[flag].eq("both")
            present = merged[flag]
        matched = _count(present)
        if matched != len(frame) or len(merged) != len(demo):
            raise QualityError(f"{source.name}: join cardinality mismatch")
        # Every projected, decoder-corrected source value must agree with the joined value.
        actual = merged.loc[present, list(frame.columns)].set_index("SEQN").sort_index()
        expected = frame.set_index("SEQN").sort_index()
        try:
            pd.testing.assert_frame_equal(actual, expected, check_exact=True)
        except AssertionError as exc:
            raise QualityError(f"{source.name}: joined decoded values changed") from exc
        coverage.append({
            "dataset": source.name,
            "source_rows": len(frame),
            "source_columns": len(frames[source.name].columns),
            "selected_columns_including_seqn": len(frame.columns),
            "unique_seqn": len(keys),
            "duplicate_seqn": 0,
            "invalid_seqn": 0,
            "orphan_seqn": 0,
            "matched_demographic_rows": matched,
            "absent_demographic_rows": len(demo) - matched,
            "coverage_fraction": matched / len(demo),
            "decoded_values_preserved": True,
        })
        for name in source.required_columns:
            if name == "SEQN":
                continue
            absent = len(demo) - matched
            within = _count(present & merged[name].isna())
            nonmissing = _count(present & merged[name].notna())
            total = _count(merged[name].isna())
            if within + absent != total or within + nonmissing != matched:
                raise QualityError(f"{source.name}: missingness accounting mismatch")
            missingness.append({
                "dataset": source.name,
                "variable": name,
                "source_absent": absent,
                "source_present": matched,
                "missing_when_present": within,
                "nonmissing_when_present": nonmissing,
                "missing_total": total,
                "missing_fraction_all": total / len(demo),
                "missing_fraction_when_present": within / matched if matched else None,
            })
    if merged["SEQN"].duplicated().any() or set(merged["SEQN"]) != spine_keys:
        raise QualityError("Demographic spine not preserved")
    merged = merged.sort_values("SEQN", kind="stable").reset_index(drop=True)
    flags = [presence_column(s) for s in sources[1:]]
    complete = _count(merged[flags].all(axis=1))
    report = {
        "report_version": 2,
        "cycle": CYCLE,
        "status": "pass",
        "scope": "raw join with XPT zero correction; no clinical recoding or filtering",
        "xpt_zero_corrections": zero_corrections,
        "merge": {
            "strategy": "one-to-one left join on SEQN, sorted by SEQN",
            "demographic_rows": len(demo),
            "merged_rows": len(merged),
            "merged_columns": len(merged.columns),
            "raw_columns_including_seqn": len(merged.columns) - len(flags),
            "presence_flags": flags,
            "unique_seqn": int(merged["SEQN"].nunique()),
            "duplicate_seqn": 0,
            "lost_demographic_rows": 0,
            "all_sources_present": complete,
            "at_least_one_source_absent": len(merged) - complete,
            "column_names": list(merged.columns),
        },
        "sources": coverage,
        "missingness": missingness,
        "raw_diagnostics": _diagnostics(merged, sources),
    }
    return merged, report


def _validate_frozen_diagnostics(report: dict) -> None:
    """Compare frozen DEMO_J with published CDC codebook frequencies."""
    diagnostics = report["raw_diagnostics"]
    expected = {
        "interview_only_raw": 550,
        "examined_raw": 8704,
        "mec_weight_missing": 0,
        "mec_weight_zero": 550,
        "mec_weight_negative": 0,
        "interview_only_nonzero_or_missing_weight": 0,
        "examined_nonpositive_or_missing_weight": 0,
        "strata_count": 15,
        "nested_stratum_psu_count": 30,
    }
    for field, value in expected.items():
        if diagnostics[field] != value:
            raise QualityError(f"DEMO_J codebook mismatch for {field}")
    for source, counts in diagnostics["exam_file_coverage"].items():
        if any(counts.values()):
            raise QualityError(f"{source}: examination status coverage mismatch")


def _csv_bytes(frame: pd.DataFrame) -> bytes:
    payload = frame.to_csv(index=False, lineterminator="\n").encode("utf-8")
    restored = pd.read_csv(
        io.BytesIO(payload), dtype=frame.dtypes.to_dict(), float_precision="round_trip",
    )
    try:
        pd.testing.assert_frame_equal(frame, restored, check_exact=True)
    except AssertionError as exc:
        raise QualityError("Merged CSV failed exact numeric/boolean round-trip") from exc
    return payload


def render_report(report: dict) -> str:
    """Human-readable aggregate report, deterministically derived from the JSON."""
    merge = report["merge"]
    lines = [
        "# NHANES 2017–2018 — Phase 3 data quality",
        "",
        "Scope: raw source coverage and one-to-one joins. No clinical derivations,",
        "exclusions, imputation, weights or statistical estimates are applied here.",
        "",
        f"- Demographic records preserved: {merge['merged_rows']:,}/{merge['demographic_rows']:,}",
        f"- Merged columns: {merge['merged_columns']}",
        f"- Unique SEQN: {merge['unique_seqn']:,}; duplicates: {merge['duplicate_seqn']}",
        f"- Present in all six sources: {merge['all_sources_present']:,}",
        f"- At least one component absent: {merge['at_least_one_source_absent']:,}",
        "",
        "## Source coverage",
        "",
        "| Source | Rows | Matched | Absent | Coverage | Orphans | Duplicates |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report["sources"]:
        lines.append(
            f"| {row['dataset']} | {row['source_rows']:,} | "
            f"{row['matched_demographic_rows']:,} | {row['absent_demographic_rows']:,} | "
            f"{row['coverage_fraction']:.2%} | {row['orphan_seqn']} | {row['duplicate_seqn']} |"
        )
    lines.extend([
        "", "## Raw missingness", "",
        "Blank SAS values only. Special response codes remain unchanged. Source absence",
        "and blank values within present records are counted separately.",
        "",
        "| Variable | Source | Source absent | Missing in source | Nonmissing in source | "
        "Total missing | Missing among present |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for row in report["missingness"]:
        rate = row["missing_fraction_when_present"]
        rate_text = f"{rate:.2%}" if rate is not None else "NA"
        lines.append(
            f"| {row['variable']} | {row['dataset']} | {row['source_absent']:,} | "
            f"{row['missing_when_present']:,} | {row['nonmissing_when_present']:,} | "
            f"{row['missing_total']:,} | {rate_text} |"
        )
    lines.extend(["", "## XPT zero decoding corrections", "",
                  "Exact 2^-260 decoder artifacts restored to zero; not clinical recoding.", ""])
    for source, counts in report["xpt_zero_corrections"].items():
        details = "; ".join(f"{name}={count}" for name, count in counts.items())
        lines.append(f"- {source}: {details or 'none'}")
    lines.extend(["", "## Raw design diagnostics", ""])
    for key, value in report["raw_diagnostics"].items():
        if isinstance(value, dict):
            for source, counts in value.items():
                lines.append(f"- {source}: " + "; ".join(f"{k}={v}" for k, v in counts.items()))
        else:
            lines.append(f"- {key}: {value:,}")
    output = report["output"]
    lines.extend([
        "", "## Reproducibility", "",
        f"- Reader: pandas {report['reader_version']}",
        f"- Merged CSV SHA-256: `{output['sha256']}`",
        f"- Merged CSV size: {output['bytes']:,} bytes",
        "- Exact CSV round-trip validated. The participant-level CSV is not published.",
        "- Source hashes are listed in the companion JSON; retrieval timestamps are omitted.",
        "- Coverage is not the final analytic sample. Skip logic and survey domains follow",
        "  in Phase 4. Small raw counts are not inferential statistics.",
    ])
    return "\n".join(lines) + "\n"


def run_quality(
    raw_dir: Path, reference: Path, output: Path, report_path: Path, markdown_path: Path,
    *, sources: tuple[Source, ...] = SOURCES,
) -> dict:
    """Verify inputs, construct the merged dataset, and write three atomic outputs."""
    destinations = [p.resolve() for p in (output, report_path, markdown_path)]
    if len(set(destinations)) != 3 or reference.resolve() in destinations:
        raise QualityError("Output paths must be distinct from each other and the reference")
    if any(p.is_relative_to(raw_dir.resolve()) for p in destinations):
        raise QualityError("Output paths must not overwrite raw sources")
    frames, hashes = load_verified_sources(raw_dir, reference, sources)
    merged, report = merge_sources(frames, sources)
    if sources == SOURCES:
        _validate_frozen_diagnostics(report)
    payload = _csv_bytes(merged)
    report["source_sha256"] = hashes
    report["reference_manifest_sha256"] = _sha(reference.read_bytes())
    report["reader_version"] = pd.__version__
    report["output"] = {
        "format": "csv", "sha256": _sha(payload), "bytes": len(payload),
        "exact_roundtrip": True,
    }
    # Publish only after all computations and validations succeed. Each replacement is atomic;
    # these three replacements are not a transactional group. Concurrent runs are unsupported.
    json_payload = _json_bytes(report)
    md_payload = render_report(report).encode("utf-8")
    _atomic_write(output, payload)
    _atomic_write(markdown_path, md_payload)
    _atomic_write(report_path, json_payload)
    return {
        "status": "ok",
        "rows": len(merged), "columns": len(merged.columns),
        "output": str(output), "report": str(report_path), "markdown": str(markdown_path),
    }
