"""HTTP boundary tests; no network access is required."""

from urllib.error import HTTPError, URLError

import pytest

from nhanes_sleep import ingestion
from nhanes_sleep.ingestion import IngestionError
from nhanes_sleep.sources import SOURCES

SOURCE = SOURCES[0]


class Response:
    def __init__(self, *, data=b"abc", url=SOURCE.url, status=200, headers=None):
        self.data = data
        self.url = url
        self.status = status
        self.headers = headers if headers is not None else {"Content-Length": "3"}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def geturl(self):
        return self.url

    def read(self, size):
        return self.data[:size]


def test_download_metadata(monkeypatch):
    response = Response(headers={"Content-Length": "3", "ETag": "test-etag"})
    monkeypatch.setattr(ingestion, "urlopen", lambda *a, **k: response)
    data, meta = ingestion._download(SOURCE)
    assert data == b"abc"
    assert meta["final_url"] == SOURCE.url
    assert meta["http_etag"] == "test-etag"
    assert meta["retrieved_at_utc"].endswith("+00:00")


@pytest.mark.parametrize(
    "response,pattern",
    [
        (Response(headers={"Content-Length": "4"}), "incomplete download"),
        (Response(headers={"Content-Length": "abc"}), "invalid Content-Length"),
        (Response(url="https://example.org/DEMO_J.xpt"), "unexpected download URL"),
        (Response(status=206), "expected HTTP 200"),
    ],
)
def test_invalid_response(monkeypatch, response, pattern):
    monkeypatch.setattr(ingestion, "urlopen", lambda *a, **k: response)
    with pytest.raises(IngestionError, match=pattern):
        ingestion._download(SOURCE)


def test_size_limit(monkeypatch):
    monkeypatch.setattr(ingestion, "MAX_BYTES", 2)
    monkeypatch.setattr(ingestion, "urlopen", lambda *a, **k: Response())
    with pytest.raises(IngestionError, match="exceeds size limit"):
        ingestion._download(SOURCE)


def test_retry_network_error(monkeypatch):
    calls = []

    def open_url(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise URLError("temporary")
        return Response()

    monkeypatch.setattr(ingestion, "urlopen", open_url)
    monkeypatch.setattr(ingestion.time, "sleep", lambda _: None)
    assert ingestion._download(SOURCE)[0] == b"abc"
    assert len(calls) == 2


def test_nonretryable_http_status(monkeypatch):
    calls = []

    def open_url(*args, **kwargs):
        calls.append(1)
        raise HTTPError(SOURCE.url, 404, "not found", {}, None)

    monkeypatch.setattr(ingestion, "urlopen", open_url)
    with pytest.raises(IngestionError, match="HTTP 404"):
        ingestion._download(SOURCE)
    assert len(calls) == 1


def test_retry_exhausted(monkeypatch):
    calls = []

    def open_url(*args, **kwargs):
        calls.append(1)
        raise HTTPError(SOURCE.url, 503, "unavailable", {}, None)

    monkeypatch.setattr(ingestion, "urlopen", open_url)
    monkeypatch.setattr(ingestion.time, "sleep", lambda _: None)
    with pytest.raises(IngestionError, match="HTTP 503"):
        ingestion._download(SOURCE)
    assert len(calls) == 3


@pytest.mark.parametrize("value", [None, "", "https://[bad", "http://wwwn.cdc.gov"])
def test_malformed_cached_url(value):
    assert not ingestion._official_url(value, SOURCE)
