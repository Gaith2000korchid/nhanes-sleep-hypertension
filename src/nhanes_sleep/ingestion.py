"""Download, verify and describe raw CDC SAS transport files.

Only file-level metadata leave this module's CLI. No participant-level records
are emitted, recoded, merged or published by ingestion.
"""

import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import pandas as pd

from nhanes_sleep.sources import CYCLE, SOURCES, Source

MAX_BYTES = 32 * 1024 * 1024
XPT_HEADER = b"HEADER RECORD*******LIBRARY HEADER RECORD!!!!!!!"
MANIFEST_VERSION = 1
RETRY_CODES = {429, 500, 502, 503, 504}


class IngestionError(RuntimeError):
    """Acquisition or integrity verification failed."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise IngestionError(f"Cannot read metadata {path.name}") from exc
    if not isinstance(data, dict):
        raise IngestionError(f"Invalid metadata {path.name}")
    return data


def _official_url(url: str, source: Source) -> bool:
    if not isinstance(url, str):
        return False
    try:
        actual = urlsplit(url)
    except ValueError:
        return False
    expected = urlsplit(source.url)
    return (
        actual.scheme == "https"
        and actual.netloc.lower() == expected.netloc.lower()
        and actual.path.lower() == expected.path.lower()
        and not actual.query
        and not actual.fragment
    )


def _download(source: Source, timeout: float = 45, attempts: int = 3) -> tuple[bytes, dict]:
    request = Request(
        source.url,
        headers={
            "User-Agent": "nhanes-sleep-hypertension/0.1 (public NCHS research data)",
            "Accept": "application/octet-stream,*/*",
        },
    )
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=timeout) as response:
                final_url = response.geturl()
                if not _official_url(final_url, source):
                    raise IngestionError(f"{source.name}: unexpected download URL")
                if response.status != 200:
                    raise IngestionError(f"{source.name}: expected HTTP 200")
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise IngestionError(f"{source.name}: download exceeds size limit")
                expected = response.headers.get("Content-Length")
                if expected is not None:
                    try:
                        declared = int(expected)
                    except ValueError as exc:
                        raise IngestionError(f"{source.name}: invalid Content-Length") from exc
                    if declared != len(data):
                        raise IngestionError(f"{source.name}: incomplete download")
                return data, {
                    "final_url": final_url,
                    "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                    "http_last_modified": response.headers.get("Last-Modified"),
                    "http_etag": response.headers.get("ETag"),
                }
        except HTTPError as exc:
            if exc.code not in RETRY_CODES or attempt + 1 == attempts:
                raise IngestionError(f"{source.name}: HTTP {exc.code}") from exc
        except (URLError, TimeoutError, OSError) as exc:
            if attempt + 1 == attempts:
                raise IngestionError(f"{source.name}: network download failed") from exc
        time.sleep(2**attempt)
    raise IngestionError(f"{source.name}: no download attempts")


def read_xpt(path: Path, source: Source) -> pd.DataFrame:
    """Parse raw XPT using pandas; preserve values, missingness and column order."""
    try:
        with path.open("rb") as handle:
            if handle.read(len(XPT_HEADER)) != XPT_HEADER:
                raise IngestionError(f"{source.name}: invalid SAS XPT header")
        frame = pd.read_sas(path, format="xport", encoding="latin-1")
    except IngestionError:
        raise
    except Exception as exc:
        # Do not echo row values or parser internals into public logs.
        raise IngestionError(f"{source.name}: XPT parser failed") from exc
    if not frame.columns.is_unique:
        raise IngestionError(f"{source.name}: duplicate column names")
    missing = set(source.required_columns) - set(frame.columns)
    if missing:
        raise IngestionError(f"{source.name}: missing columns {sorted(missing)}")
    if len(frame) != source.expected_rows:
        raise IngestionError(
            f"{source.name}: expected {source.expected_rows} rows, got {len(frame)}"
        )
    for name in source.required_columns:
        if not pd.api.types.is_numeric_dtype(frame[name]):
            raise IngestionError(f"{source.name}: nonnumeric required column {name}")
    return frame


def _describe(path: Path, source: Source, data: bytes, metadata: dict) -> dict:
    if not _official_url(metadata.get("final_url", ""), source):
        raise IngestionError(f"{source.name}: invalid cached source URL")
    if not isinstance(metadata.get("retrieved_at_utc"), str):
        raise IngestionError(f"{source.name}: missing retrieval timestamp")
    frame = read_xpt(path, source)
    return {
        "dataset": source.name,
        "filename": source.filename,
        "source_url": source.url,
        "codebook_url": source.codebook,
        "final_url": metadata["final_url"],
        "retrieved_at_utc": metadata["retrieved_at_utc"],
        "http_last_modified": metadata.get("http_last_modified"),
        "http_etag": metadata.get("http_etag"),
        "bytes": len(data),
        "sha256": _digest(data),
        "rows": len(frame),
        "columns": len(frame.columns),
        "column_names": list(frame.columns),
        "required_columns": list(source.required_columns),
        "expected_rows": source.expected_rows,
    }


def _check_reference(record: dict, reference: dict | None) -> None:
    if reference is None:
        return
    for field in ("dataset", "source_url", "sha256", "bytes", "rows", "column_names"):
        if record.get(field) != reference.get(field):
            raise IngestionError(f"{record['dataset']}: reference mismatch for {field}")


def _acquire(
    source: Source,
    raw_dir: Path,
    *,
    offline: bool,
    refresh: bool,
    reference: dict | None,
) -> tuple[dict, str]:
    path = raw_dir / source.filename
    sidecar = raw_dir / f"{source.name}.metadata.json"
    if not refresh and (path.exists() or sidecar.exists()):
        if not path.is_file() or not sidecar.is_file():
            raise IngestionError(f"{source.name}: incomplete cache; use --refresh")
        meta = _read_json(sidecar)
        try:
            if path.stat().st_size > MAX_BYTES:
                raise IngestionError(f"{source.name}: cached file exceeds size limit")
            data = path.read_bytes()
        except OSError as exc:
            raise IngestionError(f"{source.name}: cache read failed") from exc
        if meta.get("source_url") != source.url or meta.get("sha256") != _digest(data):
            raise IngestionError(f"{source.name}: cache integrity mismatch; use --refresh")
        record = _describe(path, source, data, meta)
        _check_reference(record, reference)
        return record, "cache"
    if offline:
        raise IngestionError(f"{source.name}: missing cache in offline mode")

    data, meta = _download(source)
    raw_dir.mkdir(parents=True, exist_ok=True)
    # Validate in a temporary location before replacing any existing cache.
    with tempfile.TemporaryDirectory(dir=raw_dir) as directory:
        candidate = Path(directory) / source.filename
        candidate.write_bytes(data)
        record = _describe(candidate, source, data, meta)
        _check_reference(record, reference)
        os.replace(candidate, path)
    _atomic_write(sidecar, _json_bytes(record))
    return record, "download"


def ingest(
    raw_dir: Path,
    manifest_path: Path,
    *,
    offline: bool = False,
    refresh: bool = False,
    reference_manifest: Path | None = None,
    sources: tuple[Source, ...] = SOURCES,
) -> dict:
    """Return acquisition counts; write manifest only after every source validates.

    The default reference is optional until the first verified real run. A supplied
    reference requires exact source hashes and schema; retrieval timestamps may differ.
    """
    if offline and refresh:
        raise IngestionError("--offline and --refresh cannot be combined")
    references = {}
    if reference_manifest is not None:
        previous = _read_json(reference_manifest)
        if previous.get("cycle") != CYCLE or previous.get("manifest_version") != 1:
            raise IngestionError("Incompatible reference manifest")
        entries = previous.get("datasets")
        if not isinstance(entries, list) or not all(isinstance(x, dict) for x in entries):
            raise IngestionError("Invalid reference datasets")
        references = {entry.get("dataset"): entry for entry in entries}
        if len(references) != len(entries) or set(references) != {s.name for s in sources}:
            raise IngestionError("Reference source set mismatch")
    records = []
    counts = {"download": 0, "cache": 0}
    for source in sources:
        record, mode = _acquire(
            source, raw_dir, offline=offline, refresh=refresh,
            reference=references.get(source.name),
        )
        records.append(record)
        counts[mode] += 1
    manifest = {
        "manifest_version": MANIFEST_VERSION,
        "cycle": CYCLE,
        "reader": {"name": "pandas", "version": pd.__version__, "format": "xport"},
        "datasets": records,
    }
    _atomic_write(manifest_path, _json_bytes(manifest))
    return {"status": "ok", "datasets": len(records), **counts,
            "manifest": str(manifest_path)}
