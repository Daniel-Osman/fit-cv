"""Tests for fit-cv job ingestion (M2-1; FR-02, T05).

Contract: docs/specs/02-ingestion.md, tasks/todo.md M2-1.
Public API under test:
    fit_cv.ingest.IngestedJob
    fit_cv.ingest.IngestError (subclass of ValueError)
    fit_cv.ingest.ingest_source(source, *, stdin_text=None) -> IngestedJob
"""

from __future__ import annotations

import hashlib
from pathlib import Path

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


@pytest.mark.parametrize(
    "source",
    [
        "https://example.com/job.txt",
        "http://example.com/job",
    ],
)
def test_url_source_raises_ingest_error(source):
    _IngestedJob, IngestError, ingest_source = _api()

    with pytest.raises(IngestError) as excinfo:
        ingest_source(source)

    message = str(excinfo.value)
    assert isinstance(excinfo.value, ValueError)
    assert "url" in message.lower(), (
        f"IngestError for a URL source must mention URL ingestion: {message}"
    )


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
