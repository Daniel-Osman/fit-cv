"""Job-description ingestion (contract docs/specs/02-ingestion.md; FR-02/T05).

Reads a local file or stdin as raw bytes, hashes the raw bytes (SHA-256,
lowercase hex) before any cleaning, decodes UTF-8 strictly, cleans HTML to
text when the file suffix says HTML (``.html``/``.htm``, case-insensitive —
the recorded detection choice for this slice), passes plain text and
Markdown through unchanged, then truncates the cleaned text to 30,000
characters (spec.md §9.4; deterministic truncation is the recorded mechanics
at this boundary). Ingestion produces text only — no interpretation happens
here. URL sources raise IngestError: URL ingestion is the conditional M2-1b
slice, not built yet. Exit-code mapping (3) lands with CLI wiring in M2-5;
this module raises the typed error only.

HTML cleaning uses trafilatura content-in only (never a fetch), probed
against the installed version's ``extract`` signature: ``output_format="txt"``,
``favor_recall=True`` (for job text, keeping requirements matters more than
dropping boilerplate), ``include_comments=False`` (page comments are not job
content). Same input bytes always produce the same cleaned text.
"""

from __future__ import annotations

import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

import trafilatura

MAX_CHARS = 30_000

_HTML_SUFFIXES = frozenset({".html", ".htm"})


class IngestError(ValueError):
    """A job source could not be read, decoded, or cleaned to readable text."""


@dataclass(frozen=True)
class IngestedJob:
    """Cleaned job text plus provenance over the raw input bytes."""

    text: str
    source_kind: str
    source_hash: str


def _read_stdin_bytes() -> bytes:
    buffer = getattr(sys.stdin, "buffer", None)
    if buffer is not None:
        return buffer.read()
    return sys.stdin.read().encode("utf-8")


def ingest_source(source: str | Path, *, stdin_text: str | None = None) -> IngestedJob:
    """Ingest a job description from a file path or ``"-"`` (stdin).

    ``stdin_text`` supplies stdin content directly (used when source is
    ``"-"`` and by tests); otherwise ``sys.stdin`` is read. Raises
    IngestError for URL sources, missing/unreadable files, undecodable
    bytes, empty or whitespace-only input, and HTML yielding no text.
    """
    source_str = str(source)
    if source_str.startswith(("http://", "https://")):
        raise IngestError(
            f"URL ingestion is not built yet (conditional): {source_str!r} — "
            "supply the job text as a local file or via stdin ('-') instead"
        )

    if source_str == "-":
        source_kind = "stdin"
        raw = (
            stdin_text.encode("utf-8")
            if stdin_text is not None
            else _read_stdin_bytes()
        )
        suffix = ""
    else:
        source_kind = "file"
        path = Path(source)
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise IngestError(f"cannot read job file {path}: {exc}") from exc
        suffix = path.suffix.lower()

    source_hash = hashlib.sha256(raw).hexdigest()

    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise IngestError(f"job input is not valid UTF-8: {exc}") from exc

    if suffix in _HTML_SUFFIXES:
        cleaned = trafilatura.extract(
            decoded,
            output_format="txt",
            favor_recall=True,
            include_comments=False,
        )
        if cleaned is None or not cleaned.strip():
            raise IngestError("HTML job input yielded no readable text")
        cleaned = cleaned.strip()
    else:
        cleaned = decoded

    if not cleaned.strip():
        raise IngestError("job input is empty or whitespace-only")

    return IngestedJob(
        text=cleaned[:MAX_CHARS],
        source_kind=source_kind,
        source_hash=source_hash,
    )
