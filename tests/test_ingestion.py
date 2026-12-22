"""Offline unit and integration tests using synthetic, nonparticipant XPT fixtures."""

import hashlib
import json
import struct
from pathlib import Path

import pandas as pd
import pytest

from nhanes_sleep import ingestion
from nhanes_sleep.cli import main
from nhanes_sleep.ingestion import IngestionError, ingest, read_xpt
from nhanes_sleep.sources import SOURCES, Source

SOURCE = Source("TEST_J", 2, ("SEQN", "VALUE"))


def xpt_bytes() -> bytes:
    """Create a minimal SAS v5 transport file with two numeric fields, two records.

    IBM hexadecimal floats for 1, 2, 7 and 9 are constructed independently of pandas.
    """
    def record(data: bytes) -> bytes:
        return data.ljust(80, b" ")

    def namestr(name: bytes, pos: int, index: int) -> bytes:
        return struct.pack(
            ">hhhh8s40s8shhh2s8shhl52s",
            1, 0, 8, index, name.ljust(8), b" " * 40, b" " * 8,
            0, 0, 0, b"  ", b" " * 8, 0, 0, pos, b"\x00" * 52,
        )

    def ibm(value: int) -> bytes:
        return bytes([0x41, value << 4]) + b"\x00" * 6

    return b"".join([
        record(b"HEADER RECORD*******LIBRARY HEADER RECORD!!!!!!!000000000000000000000000000000"),
        record(b"SAS     SAS     SASLIB  6.06    bsd4.2" + b" " * 24 + b"01JAN20:00:00:00"),
        record(b"01JAN20:00:00:00"),
        record(b"HEADER RECORD*******MEMBER  HEADER RECORD!!!!!!!000000000000000001600000000140"),
        record(b"HEADER RECORD*******DSCRPTR HEADER RECORD!!!!!!!000000000000000000000000000000"),
        record(b"SAS     TEST    SASDATA 6.06    bsd4.2" + b" " * 24 + b"01JAN20:00:00:00"),
        record(b"01JAN20:00:00:00"),
        record(b"HEADER RECORD*******NAMESTR HEADER RECORD!!!!!!!000000000200000000000000000000"),
        (namestr(b"SEQN", 0, 1) + namestr(b"VALUE", 8, 2)).ljust(320, b" "),
        record(b"HEADER RECORD*******OBS     HEADER RECORD!!!!!!!000000000000000000000000000000"),
        record(ibm(1) + ibm(7) + ibm(2) + ibm(9)),
    ])


@pytest.fixture
def payload():
    return xpt_bytes()


@pytest.fixture
def fake_download(monkeypatch, payload):
    calls = []

    def download(source):
        calls.append(source.name)
        return payload, {
            "final_url": source.url,
            "retrieved_at_utc": "2026-12-22T00:00:00+00:00",
            "http_etag": None,
            "http_last_modified": None,
        }

    monkeypatch.setattr(ingestion, "_download", download)
    return calls


def run(tmp_path, **kwargs):
    return ingest(
        tmp_path / "raw", tmp_path / "manifest.json", sources=(SOURCE,), **kwargs
    )


def manifest(tmp_path):
    return json.loads((tmp_path / "manifest.json").read_text())


def test_catalogue():
    assert len(SOURCES) == 6
    assert len({s.name for s in SOURCES}) == 6
    assert all("SEQN" in s.required_columns for s in SOURCES)
    assert all(s.url.startswith("https://wwwn.cdc.gov/") for s in SOURCES)


def test_real_parser_on_synthetic_xpt(tmp_path, payload):
    path = tmp_path / "test.xpt"
    path.write_bytes(payload)
    frame = read_xpt(path, SOURCE)
    assert list(frame.columns) == ["SEQN", "VALUE"]
    assert frame["SEQN"].tolist() == [1, 2]
    assert frame["VALUE"].tolist() == [7, 9]


def test_ingestion_and_deterministic_offline_replay(tmp_path, fake_download, payload):
    result = run(tmp_path)
    assert result["download"] == 1 and result["cache"] == 0
    before = (tmp_path / "manifest.json").read_bytes()
    item = manifest(tmp_path)["datasets"][0]
    assert item["sha256"] == hashlib.sha256(payload).hexdigest()
    assert item["bytes"] == len(payload)
    assert item["rows"] == 2 and item["columns"] == 2
    assert item["column_names"] == ["SEQN", "VALUE"]
    assert run(tmp_path, offline=True)["cache"] == 1
    assert (tmp_path / "manifest.json").read_bytes() == before
    assert fake_download == ["TEST_J"]


def test_cache_online_reused(tmp_path, fake_download):
    run(tmp_path)
    assert run(tmp_path)["cache"] == 1
    assert len(fake_download) == 1
    assert run(tmp_path, refresh=True)["download"] == 1
    assert len(fake_download) == 2


def test_no_offline_download(tmp_path, fake_download):
    with pytest.raises(IngestionError, match="missing cache"):
        run(tmp_path, offline=True)
    assert fake_download == []
    assert not (tmp_path / "manifest.json").exists()


def test_corrupt_cache_fails_closed(tmp_path, fake_download):
    run(tmp_path)
    path = tmp_path / "raw" / SOURCE.filename
    path.write_bytes(b"corrupted")
    with pytest.raises(IngestionError, match="cache integrity"):
        run(tmp_path)
    assert len(fake_download) == 1


def test_missing_sidecar_fails(tmp_path, fake_download):
    run(tmp_path)
    (tmp_path / "raw" / "TEST_J.metadata.json").unlink()
    with pytest.raises(IngestionError, match="incomplete cache"):
        run(tmp_path)


def test_corrupt_sidecar_fails(tmp_path, fake_download):
    run(tmp_path)
    (tmp_path / "raw" / "TEST_J.metadata.json").write_text("not JSON")
    with pytest.raises(IngestionError, match="Cannot read metadata"):
        run(tmp_path)


def test_invalid_download_does_not_replace_cache(tmp_path, fake_download, monkeypatch):
    run(tmp_path)
    path = tmp_path / "raw" / SOURCE.filename
    before = path.read_bytes()
    monkeypatch.setattr(
        ingestion, "_download",
        lambda source: (b"<html>not an XPT</html>", {
            "final_url": source.url, "retrieved_at_utc": "2026-12-22T00:00:00Z",
        }),
    )
    with pytest.raises(IngestionError, match="invalid SAS XPT header"):
        run(tmp_path, refresh=True)
    assert path.read_bytes() == before


def test_schema_and_row_count(tmp_path, payload):
    path = tmp_path / "test.xpt"
    path.write_bytes(payload)
    with pytest.raises(IngestionError, match="missing columns"):
        read_xpt(path, Source("TEST_J", 2, ("SEQN", "MISSING")))
    with pytest.raises(IngestionError, match="expected 3 rows"):
        read_xpt(path, Source("TEST_J", 3, ("SEQN",)))


def test_nonnumeric_required_column(tmp_path, payload, monkeypatch):
    path = tmp_path / "test.xpt"
    path.write_bytes(payload)
    monkeypatch.setattr(
        pd, "read_sas", lambda *a, **k: pd.DataFrame({"SEQN": ["1", "2"], "VALUE": [7, 9]})
    )
    with pytest.raises(IngestionError, match="nonnumeric"):
        read_xpt(path, SOURCE)


def test_reference_verification(tmp_path, fake_download):
    run(tmp_path)
    reference = tmp_path / "reference.json"
    reference.write_bytes((tmp_path / "manifest.json").read_bytes())
    assert run(tmp_path, offline=True, reference_manifest=reference)["cache"] == 1
    changed = json.loads(reference.read_text())
    changed["datasets"][0]["sha256"] = "0" * 64
    reference.write_text(json.dumps(changed))
    with pytest.raises(IngestionError, match="reference mismatch for sha256"):
        run(tmp_path, refresh=True, reference_manifest=reference)


def test_wrong_reference_sources(tmp_path, fake_download):
    run(tmp_path)
    ref = tmp_path / "reference.json"
    ref.write_text(json.dumps({"cycle": "2017-2018", "manifest_version": 1, "datasets": []}))
    with pytest.raises(IngestionError, match="Reference source set"):
        run(tmp_path, reference_manifest=ref)


def test_incompatible_modes(tmp_path):
    with pytest.raises(IngestionError, match="cannot be combined"):
        run(tmp_path, offline=True, refresh=True)


def test_cli_offline_error(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        ingestion, "_download", lambda source: pytest.fail("unexpected network call")
    )
    config = Path(__file__).resolve().parents[1] / "configs" / "analysis.yaml"
    with pytest.raises(SystemExit) as exc:
        main(["ingest", "--config", str(config), "--raw-dir", str(tmp_path), "--offline"])
    assert exc.value.code == 2
    assert "missing cache" in capsys.readouterr().err
