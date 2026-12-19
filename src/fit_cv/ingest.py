"""Job-description ingestion (contract docs/specs/02-ingestion.md; FR-02/T05).

Three sources (spec.md §7 FR-02): a URL, a local file, or stdin (``"-"``).
All sources read raw bytes, hash them (SHA-256, lowercase hex) before any
cleaning, decode UTF-8 strictly, clean HTML to text when the input is HTML
(file suffix, or for URLs an HTML content type / ``.html``/``.htm`` final
URL path), pass plain text and Markdown through unchanged, then truncate
the cleaned text to 30,000 characters (spec.md §9.4; deterministic
truncation is the recorded mechanics at this boundary). Ingestion produces
text only — no interpretation happens here. Exit-code mapping (3) lands
with CLI wiring in M2-5; this module raises the typed error only.

URL ingestion (M2-1b; closed policy in docs/gate/decisions.md, spec.md
§7 FR-02 / §11): HTTP/HTTPS only; no userinfo in the URL; the host is
DNS-resolved (module-level ``_resolve_host`` seam) and every resolved
address must be a global (public) IP — IPv4-mapped IPv6 addresses are
unwrapped first — re-checked at the first hop and after every redirect;
at most 5 redirects (301/302/303/307/308, followed manually); 10 second
timeout; the body is streamed with a hard 5,000,000-byte cap. Every URL
failure is an IngestError offering the pasted-text fallback (supply the
job text as a local file or via stdin). Residual, accepted by the closed
policy: the check resolves the hostname but the connection itself is made
by hostname, so a DNS-rebinding change between check and connect is not
pinned out.

HTML cleaning uses trafilatura content-in only (never a fetch), probed
against the installed version's ``extract`` signature: ``output_format="txt"``,
``favor_recall=True`` (for job text, keeping requirements matters more than
dropping boilerplate), ``include_comments=False`` (page comments are not job
content). Same input bytes always produce the same cleaned text.
"""

from __future__ import annotations

import hashlib
import ipaddress
import socket
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx
import trafilatura

MAX_CHARS = 30_000
MAX_URL_BYTES = 5_000_000
MAX_URL_REDIRECTS = 5
URL_TIMEOUT_SECONDS = 10.0

_HTML_SUFFIXES = frozenset({".html", ".htm"})
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})

# Test seam: when set, URL fetches use this httpx transport (tests install
# httpx.MockTransport here); None means httpx's default transport.
_transport: httpx.BaseTransport | None = None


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


def _resolve_host(host: str, port: int) -> list[str]:
    """Resolve *host* to its IP address strings (test seam; see module doc)."""
    infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    ips: list[str] = []
    for info in infos:
        ip = str(info[4][0])
        if ip not in ips:
            ips.append(ip)
    return ips


def _check_destination(host: str, port: int) -> None:
    """Refuse (plain IngestError) unless every resolved IP is global."""
    try:
        ips = _resolve_host(host, port)
    except OSError as exc:
        raise IngestError("could not resolve the destination host") from exc
    if not ips:
        raise IngestError("could not resolve the destination host")
    for ip in ips:
        try:
            addr = ipaddress.ip_address(ip)
        except ValueError as exc:
            raise IngestError("destination resolved to an invalid address") from exc
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
            addr = addr.ipv4_mapped
        if not addr.is_global:
            raise IngestError("destination is not a public address")


def _validate_url(url: str) -> tuple[str, int]:
    """Validate one URL hop; return (host, port). Never echoes userinfo."""
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise IngestError("invalid URL") from exc
    if parsed.scheme not in ("http", "https"):
        raise IngestError("only http and https URLs are supported")
    if parsed.username or parsed.password:
        raise IngestError("URLs with userinfo are not supported")
    host = parsed.hostname
    if not host:
        raise IngestError("URL has no host")
    if port is None:
        port = 443 if parsed.scheme == "https" else 80
    return host, port


def _fetch_url(initial_url: str) -> tuple[bytes, bool]:
    """Fetch *initial_url* under the closed URL policy.

    Returns (raw body bytes, is_html) for the final 2xx response. Redirects
    are followed manually (max 5), re-validating and re-checking the
    destination at every hop; the body is streamed under a hard byte cap.
    Raises plain IngestError; the caller adds the fallback phrase.
    """
    current = initial_url
    redirects = 0
    with httpx.Client(
        timeout=httpx.Timeout(URL_TIMEOUT_SECONDS),
        follow_redirects=False,
        transport=_transport,
    ) as client:
        while True:
            host, port = _validate_url(current)
            _check_destination(host, port)
            try:
                with client.stream("GET", current) as response:
                    if response.status_code in _REDIRECT_STATUSES:
                        location = response.headers.get("location")
                        if not location:
                            raise IngestError("redirect response has no location")
                        if redirects >= MAX_URL_REDIRECTS:
                            raise IngestError("too many redirects")
                        redirects += 1
                        current = urljoin(current, location)
                        continue
                    if not 200 <= response.status_code < 300:
                        raise IngestError(
                            f"server returned HTTP {response.status_code}"
                        )
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        body.extend(chunk)
                        if len(body) > MAX_URL_BYTES:
                            raise IngestError("response exceeds the 5 MB cap")
                    content_type = (
                        response.headers.get("content-type", "")
                        .split(";")[0]
                        .strip()
                        .lower()
                    )
                    suffix = Path(urlsplit(current).path).suffix.lower()
                    is_html = content_type == "text/html" or suffix in _HTML_SUFFIXES
                    return bytes(body), is_html
            except httpx.HTTPError as exc:
                raise IngestError("URL fetch failed") from exc


def _ingest_url(url: str) -> IngestedJob:
    try:
        raw, is_html = _fetch_url(url)
        source_hash = hashlib.sha256(raw).hexdigest()
        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise IngestError("job input is not valid UTF-8") from exc
        if is_html:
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
    except IngestError as exc:
        raise IngestError(
            f"{exc} — supply the job text as a local file or via stdin ('-') instead"
        ) from exc
    return IngestedJob(
        text=cleaned[:MAX_CHARS],
        source_kind="url",
        source_hash=source_hash,
    )


def ingest_source(source: str | Path, *, stdin_text: str | None = None) -> IngestedJob:
    """Ingest a job description from a URL, a local file, or ``"-"`` (stdin).

    ``stdin_text`` supplies stdin content directly (used when source is
    ``"-"`` and by tests); otherwise ``sys.stdin`` is read. Raises
    IngestError for refused/unfetchable URLs, missing/unreadable files,
    undecodable bytes, empty or whitespace-only input, and HTML yielding
    no text. URL failures always offer the pasted-text fallback.
    """
    source_str = str(source)
    if "://" in source_str:
        return _ingest_url(source_str)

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
