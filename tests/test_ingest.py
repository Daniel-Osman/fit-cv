"""Tests for fit-cv job ingestion (M2-1; FR-02, T05).

Contract: docs/specs/02-ingestion.md, tasks/todo.md M2-1.
Public API under test:
    fit_cv.ingest.IngestedJob
    fit_cv.ingest.IngestError (subclass of ValueError)
    fit_cv.ingest.ingest_source(source, *, stdin_text=None) -> IngestedJob
"""

from __future__ import annotations

import hashlib
import socket
from pathlib import Path

import httpx
import pytest

MAX_CHARS = 30_000


def _api():
    """Import the locked public API lazily so every test reports the same surface."""
    from fit_cv.ingest import IngestedJob, IngestError, ingest_source

    return IngestedJob, IngestError, ingest_source


def _write_bytes(path: Path, text: str) -> bytes:
    raw = text.encode("utf-8")
    path.write_bytes(raw)
    return raw


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------------------
# File and stdin ingestion
# ---------------------------------------------------------------------------


def test_txt_file_ingests_with_file_provenance_and_raw_hash(tmp_path):
    IngestedJob, _IngestError, ingest_source = _api()
    content = "Senior backend engineer needed.\n\nRequirements: Python and SQL."
    path = tmp_path / "job.txt"
    raw = _write_bytes(path, content)

    result = ingest_source(path)

    assert isinstance(result, IngestedJob)
    assert result.text == content
    assert result.source_kind == "file"
    assert result.source_hash == _sha256(raw)
    assert len(result.source_hash) == 64


def test_markdown_passthrough_preserves_syntax(tmp_path):
    _IngestedJob, _IngestError, ingest_source = _api()
    content = "# Heading\n\n- item"
    path = tmp_path / "job.md"
    raw = _write_bytes(path, content)

    result = ingest_source(str(path))

    assert result.text == content
    assert result.source_kind == "file"
    assert result.source_hash == _sha256(raw)


def test_html_is_cleaned_to_readable_text_with_raw_hash(tmp_path):
    _IngestedJob, _IngestError, ingest_source = _api()
    html = """<!DOCTYPE html>
<html>
<head>
<title>Staff Data Engineer</title>
<script>window.track = function () { return "ignored"; };</script>
</head>
<body>
<article>
<h1>Staff Data Engineer</h1>
<p>We are hiring a backend engineer to build reliable data pipelines.</p>
<p>You will work with Python and SQL.</p>
</article>
</body>
</html>
"""
    path = tmp_path / "job.html"
    raw = _write_bytes(path, html)

    result = ingest_source(path)

    assert "Staff Data Engineer" in result.text
    assert (
        "We are hiring a backend engineer to build reliable data pipelines."
        in result.text
    )
    assert "<" not in result.text, (
        f"HTML tags must be removed from cleaned text: {result.text!r}"
    )
    assert "window.track" not in result.text, (
        f"script content must not leak into cleaned text: {result.text!r}"
    )
    assert result.source_kind == "file"
    assert result.source_hash == _sha256(raw)


def test_stdin_text_uses_stdin_provenance_and_utf8_hash():
    IngestedJob, _IngestError, ingest_source = _api()
    content = "Job description pasted through standard input.\nRequirements: Python."

    result = ingest_source("-", stdin_text=content)

    assert isinstance(result, IngestedJob)
    assert result.text == content
    assert result.source_kind == "stdin"
    assert result.source_hash == _sha256(content.encode("utf-8"))


# ---------------------------------------------------------------------------
# Failure cases (T05)
# ---------------------------------------------------------------------------


def test_empty_file_raises_ingest_error(tmp_path):
    _IngestedJob, IngestError, ingest_source = _api()
    path = tmp_path / "empty.txt"
    path.write_bytes(b"")

    with pytest.raises(IngestError) as excinfo:
        ingest_source(path)

    assert isinstance(excinfo.value, ValueError)
    assert str(excinfo.value).strip(), "IngestError must carry a non-empty message"


def test_whitespace_only_stdin_raises_ingest_error():
    _IngestedJob, IngestError, ingest_source = _api()

    with pytest.raises(IngestError) as excinfo:
        ingest_source("-", stdin_text=" \n\t  \n")

    assert isinstance(excinfo.value, ValueError)
    assert str(excinfo.value).strip(), "IngestError must carry a non-empty message"


def test_missing_file_raises_ingest_error(tmp_path):
    _IngestedJob, IngestError, ingest_source = _api()
    missing = tmp_path / "does-not-exist.txt"
    assert not missing.exists()

    with pytest.raises(IngestError) as excinfo:
        ingest_source(missing)

    assert isinstance(excinfo.value, ValueError)
    assert str(excinfo.value).strip(), "IngestError must carry a non-empty message"


def test_html_with_no_readable_text_raises_ingest_error(tmp_path):
    _IngestedJob, IngestError, ingest_source = _api()
    html = """<!DOCTYPE html>
<html>
<head>
<script>const onlyCode = "nothing readable here";</script>
</head>
<body>
<!-- comment only -->
</body>
</html>
"""
    path = tmp_path / "script-only.html"
    _write_bytes(path, html)

    with pytest.raises(IngestError) as excinfo:
        ingest_source(path)

    assert isinstance(excinfo.value, ValueError)
    assert str(excinfo.value).strip(), "IngestError must carry a non-empty message"


def test_undecodable_bytes_raise_ingest_error(tmp_path):
    _IngestedJob, IngestError, ingest_source = _api()
    path = tmp_path / "binary.txt"
    path.write_bytes(b"valid prefix \xff\xfe\xfa\xfd")

    with pytest.raises(IngestError) as excinfo:
        ingest_source(path)

    assert isinstance(excinfo.value, ValueError)
    assert str(excinfo.value).strip(), "IngestError must carry a non-empty message"


# ---------------------------------------------------------------------------
# Cap, determinism and unicode preservation
# ---------------------------------------------------------------------------


def test_long_input_truncates_to_cap(tmp_path):
    _IngestedJob, _IngestError, ingest_source = _api()
    content = "A" * (MAX_CHARS + 500)
    path = tmp_path / "long.txt"
    raw = _write_bytes(path, content)

    result = ingest_source(path)

    assert len(result.text) == MAX_CHARS
    assert result.text == content[:MAX_CHARS]
    assert result.source_hash == _sha256(raw)


def test_same_bytes_are_deterministic_and_different_bytes_change_hash(tmp_path):
    _IngestedJob, _IngestError, ingest_source = _api()
    content = "Deterministic ingestion check: Python, SQL, and data pipelines."
    first_path = tmp_path / "first.txt"
    second_path = tmp_path / "second.txt"
    changed_path = tmp_path / "changed.txt"
    raw = _write_bytes(first_path, content)
    _write_bytes(second_path, content)
    _write_bytes(changed_path, content + " Extra line.")

    first = ingest_source(first_path)
    again = ingest_source(first_path)
    other_file = ingest_source(second_path)
    changed = ingest_source(changed_path)

    assert first.text == again.text == other_file.text
    assert (
        first.source_hash == again.source_hash == other_file.source_hash == _sha256(raw)
    )
    assert changed.text != first.text
    assert changed.source_hash != first.source_hash


def test_unicode_content_is_preserved(tmp_path):
    _IngestedJob, _IngestError, ingest_source = _api()
    content = "Développeur café — naïve résumé. Emoji: 🚀. 日本語の求人。"
    path = tmp_path / "unicode.txt"
    raw = _write_bytes(path, content)

    result = ingest_source(path)

    assert result.text == content
    assert result.source_hash == _sha256(raw)


# ---------------------------------------------------------------------------
# URL ingestion (M2-1b; FR-02 URL policy, spec.md §7 / §8.3 / §11)
#
# Hermetic: pinned seams are fit_cv.ingest._resolve_host(host, port) and the
# module-global fit_cv.ingest._transport passed to httpx.Client. No test
# touches real DNS or the network. Every URL-branch IngestError must offer
# the pasted-text fallback phrase.
# ---------------------------------------------------------------------------

FALLBACK_PHRASE = "local file or via stdin"
GLOBAL_IP = "93.184.216.34"

HTML_JOB_PAGE = """<!DOCTYPE html>
<html>
<head>
<title>Staff Data Engineer</title>
<script>window.track = function () { return "ignored"; };</script>
</head>
<body>
<article>
<h1>Staff Data Engineer</h1>
<p>We are hiring a backend engineer to build reliable data pipelines.</p>
<p>You will work with Python and SQL.</p>
</article>
</body>
</html>
"""


def _url_ingest_module():
    import fit_cv.ingest as ingest_mod

    return ingest_mod


def _install_http_stub(monkeypatch, handler):
    """Install a recording MockTransport at the pinned ``_transport`` seam."""
    mod = _url_ingest_module()
    requests = []

    def recording_handler(request):
        requests.append(request)
        return handler(request)

    monkeypatch.setattr(
        mod,
        "_transport",
        httpx.MockTransport(recording_handler),
        raising=False,
    )
    return requests


def _install_resolver_stub(monkeypatch, result=None, *, raises=None):
    """Install a recording resolver at the pinned ``_resolve_host`` seam."""
    mod = _url_ingest_module()
    calls = []

    def fake_resolve(host, port):
        calls.append((host, port))
        if raises is not None:
            raise raises
        if callable(result):
            return result(host, port)
        return [GLOBAL_IP] if result is None else list(result)

    monkeypatch.setattr(mod, "_resolve_host", fake_resolve, raising=False)
    return calls


def _text_response(body, *, status=200, content_type="text/plain", location=None):
    headers = {}
    if content_type is not None:
        headers["content-type"] = content_type
    if location is not None:
        headers["location"] = location
    return httpx.Response(status, content=body, headers=headers)


def _assert_fallback_message(excinfo):
    message = str(excinfo.value)
    assert FALLBACK_PHRASE in message, (
        f"URL failure must offer the pasted-text fallback: {message!r}"
    )
    return message


def test_url_text_success_hashes_raw_bytes(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    body = b"Senior backend engineer.\n\nRequirements: Python and SQL."
    requests = _install_http_stub(monkeypatch, lambda request: _text_response(body))
    resolver_calls = _install_resolver_stub(monkeypatch)

    result = ingest_source("https://example.com/job.txt")

    assert result.text == body.decode("utf-8")
    assert result.source_kind == "url"
    assert result.source_hash == _sha256(body)
    assert len(result.source_hash) == 64
    assert resolver_calls == [("example.com", 443)]
    assert len(requests) == 1
    assert str(requests[0].url) == "https://example.com/job.txt"
    assert requests[0].method == "GET"


def test_url_plain_http_success(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    body = b"Plain HTTP job text."
    requests = _install_http_stub(monkeypatch, lambda request: _text_response(body))
    resolver_calls = _install_resolver_stub(monkeypatch)

    result = ingest_source("http://example.com/job.txt")

    assert result.text == body.decode("utf-8")
    assert result.source_kind == "url"
    assert result.source_hash == _sha256(body)
    assert resolver_calls == [("example.com", 80)]
    assert len(requests) == 1
    assert str(requests[0].url) == "http://example.com/job.txt"


def test_url_html_success_cleans_to_text_and_hashes_raw_html(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    body = HTML_JOB_PAGE.encode("utf-8")
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(body, content_type="text/html; charset=utf-8"),
    )
    _install_resolver_stub(monkeypatch)

    result = ingest_source("https://example.com/careers/staff-data-engineer")

    assert (
        "We are hiring a backend engineer to build reliable data pipelines."
        in result.text
    )
    assert "<" not in result.text, (
        f"HTML tags must be removed from cleaned text: {result.text!r}"
    )
    assert "window.track" not in result.text, (
        f"script content must not leak into cleaned text: {result.text!r}"
    )
    assert result.source_kind == "url"
    assert result.source_hash == _sha256(body)
    assert len(requests) == 1


def test_url_html_detected_by_path_suffix_when_content_type_is_plain(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    body = HTML_JOB_PAGE.encode("utf-8")
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(body, content_type="text/plain"),
    )
    _install_resolver_stub(monkeypatch)

    result = ingest_source("https://example.com/jobs/listing.html")

    assert "Staff Data Engineer" in result.text
    assert (
        "We are hiring a backend engineer to build reliable data pipelines."
        in result.text
    )
    assert "<" not in result.text, (
        f"HTML tags must be removed from cleaned text: {result.text!r}"
    )
    assert result.source_kind == "url"
    assert result.source_hash == _sha256(body)
    assert len(requests) == 1


def test_url_text_truncates_to_cap(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    content = "A" * (MAX_CHARS + 500)
    body = content.encode("utf-8")
    _install_http_stub(monkeypatch, lambda request: _text_response(body))
    _install_resolver_stub(monkeypatch)

    result = ingest_source("https://example.com/job.txt")

    assert len(result.text) == MAX_CHARS
    assert result.text == content[:MAX_CHARS]
    assert result.source_kind == "url"
    assert result.source_hash == _sha256(body)


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "10.0.0.5",
        "172.16.0.1",
        "192.168.1.1",
        "169.254.1.1",
        "::1",
    ],
)
def test_url_direct_blocked_destination_refused_before_request(monkeypatch, ip):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"blocked destination must never be fetched"),
    )
    resolver_calls = _install_resolver_stub(monkeypatch, [ip])

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert resolver_calls == [("example.com", 443)], (
        "destination host must be DNS-resolved and checked before any request"
    )
    assert requests == [], "blocked destination must never be contacted"


def test_url_refused_when_any_resolved_ip_is_non_global(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"blocked destination must never be fetched"),
    )
    resolver_calls = _install_resolver_stub(monkeypatch, [GLOBAL_IP, "10.0.0.5"])

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert resolver_calls == [("example.com", 443)]
    assert requests == [], "any non-global resolved address must block the request"


def test_url_ipv4_mapped_ipv6_destination_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"blocked destination must never be fetched"),
    )
    resolver_calls = _install_resolver_stub(monkeypatch, ["::ffff:127.0.0.1"])

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert resolver_calls == [("example.com", 443)]
    assert requests == [], "IPv4-mapped loopback must be blocked"


def test_url_redirect_to_private_destination_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()

    def handler(request):
        assert str(request.url) == "https://example.com/job.txt"
        return _text_response(
            b"",
            status=302,
            content_type=None,
            location="https://other.example/job",
        )

    requests = _install_http_stub(monkeypatch, handler)

    def resolve(host, port):
        if host == "other.example":
            return ["10.0.0.5"]
        return [GLOBAL_IP]

    resolver_calls = _install_resolver_stub(monkeypatch, resolve)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1, (
        "only the first hop may be fetched; the blocked redirect target must not be"
    )
    assert ("example.com", 443) in resolver_calls
    assert ("other.example", 443) in resolver_calls, (
        "redirect destination must be DNS-resolved and re-checked before fetching"
    )


def test_url_five_redirects_allowed(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    final_body = b"Reached final job text."
    redirects = {
        "/job.txt": "/r1",
        "/r1": "/r2",
        "/r2": "/r3",
        "/r3": "/r4",
        "/r4": "/r5",
    }

    def handler(request):
        path = request.url.path
        if path in redirects:
            return _text_response(
                b"",
                status=302,
                content_type=None,
                location=redirects[path],
            )
        assert path == "/r5", f"unexpected path fetched: {path}"
        return _text_response(final_body)

    requests = _install_http_stub(monkeypatch, handler)
    resolver_calls = _install_resolver_stub(monkeypatch)

    result = ingest_source("https://example.com/job.txt")

    assert result.text == final_body.decode("utf-8")
    assert result.source_kind == "url"
    assert result.source_hash == _sha256(final_body)
    assert [request.url.path for request in requests] == [
        "/job.txt",
        "/r1",
        "/r2",
        "/r3",
        "/r4",
        "/r5",
    ]
    assert len(requests) == 6
    assert ("example.com", 443) in resolver_calls


def test_url_sixth_redirect_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    redirects = {
        "/job.txt": "/r1",
        "/r1": "/r2",
        "/r2": "/r3",
        "/r3": "/r4",
        "/r4": "/r5",
        "/r5": "/r6",
    }

    def handler(request):
        path = request.url.path
        if path in redirects:
            return _text_response(
                b"",
                status=302,
                content_type=None,
                location=redirects[path],
            )
        return _text_response(b"final fetch must not happen")

    requests = _install_http_stub(monkeypatch, handler)
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    paths = [request.url.path for request in requests]
    assert paths == ["/job.txt", "/r1", "/r2", "/r3", "/r4", "/r5"]
    assert "/r6" not in paths, "must not follow a sixth redirect"


def test_url_redirect_without_location_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"", status=302, content_type=None),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1


def test_url_http_error_status_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"error page", status=404),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1


def test_url_http_500_status_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"server error page", status=500),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1


def test_url_response_over_5mb_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    oversized = b"x" * 5_000_001
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(oversized),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1


def test_url_non_http_scheme_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"must not be fetched"),
    )
    resolver_calls = _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("ftp://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert resolver_calls == []
    assert requests == []


def test_url_with_userinfo_refused_without_leaking_credentials(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"must not be fetched"),
    )
    resolver_calls = _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://alice:s3cr3t-token@example.com/job.txt")

    message = _assert_fallback_message(excinfo)
    assert "alice" not in message, (
        f"URL userinfo must not leak into the error message: {message!r}"
    )
    assert "s3cr3t-token" not in message, (
        f"URL password must not leak into the error message: {message!r}"
    )
    assert resolver_calls == []
    assert requests == []


def test_url_missing_host_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"must not be fetched"),
    )
    resolver_calls = _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https:///job")

    message = _assert_fallback_message(excinfo)
    assert "not built" not in message.lower(), (
        f"missing-host URL must be refused as an invalid URL, not by the unbuilt stub: {message!r}"
    )
    assert resolver_calls == []
    assert requests == []


def test_url_resolver_failure_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"must not be fetched"),
    )
    resolver_calls = _install_resolver_stub(
        monkeypatch,
        raises=socket.gaierror(-2, "Name or service not known"),
    )

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://nonexistent.example/job.txt")

    _assert_fallback_message(excinfo)
    assert resolver_calls == [("nonexistent.example", 443)]
    assert requests == []


def test_url_html_with_no_readable_text_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    script_only = """<!DOCTYPE html>
<html>
<head>
<script>const onlyCode = "nothing readable here";</script>
</head>
<body>
<!-- comment only -->
</body>
</html>
"""
    body = script_only.encode("utf-8")
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(body, content_type="text/html"),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.html")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1


def test_url_request_timeout_is_ten_seconds(monkeypatch):
    _IngestedJob, _IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(b"job text"),
    )
    _install_resolver_stub(monkeypatch)

    ingest_source("https://example.com/job.txt")

    assert len(requests) == 1
    timeout = requests[0].extensions.get("timeout")
    assert timeout == {
        "connect": 10.0,
        "read": 10.0,
        "write": 10.0,
        "pool": 10.0,
    }, f"URL fetch must use a 10 second timeout, saw: {timeout!r}"


@pytest.mark.parametrize("body", [b"", b" \n\t \n"])
def test_url_empty_or_whitespace_body_refused(monkeypatch, body):
    _IngestedJob, IngestError, ingest_source = _api()
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(body),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1


def test_url_invalid_utf8_body_refused(monkeypatch):
    _IngestedJob, IngestError, ingest_source = _api()
    body = b"valid prefix \xff\xfe\xfa\xfd"
    requests = _install_http_stub(
        monkeypatch,
        lambda request: _text_response(body),
    )
    _install_resolver_stub(monkeypatch)

    with pytest.raises(IngestError) as excinfo:
        ingest_source("https://example.com/job.txt")

    _assert_fallback_message(excinfo)
    assert len(requests) == 1
