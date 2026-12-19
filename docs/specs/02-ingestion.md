# 02 — Job ingestion

Status: capability contract derived from spec.md v1.0 (frozen); implemented, including URL ingestion (M2-1b, 2026-12-20).
Owns: FR-02. Tests: T05.
Later module/test area: `src/fit_cv/ingest.py`; `tests/test_ingest.py` (spec.md §5.3).

## Inputs / outputs

- Inputs (exactly three, spec.md §7 FR-02): a URL (`fit-cv apply https://example.com/job`), a local file (`fit-cv apply job.txt`), or standard input (`fit-cv apply -`).
- Output: cleaned job text (plain string) plus provenance for the pipeline: the source kind and a `source_hash` that lands on `JobSpec` (spec.md §6.2) and in artifacts (spec.md §7 FR-10). Ingestion produces text only — no requirement interpretation happens here (that is `03-job-extraction.md`).
- Formats supported (spec.md §7 FR-02): plain text, Markdown, and publicly accessible HTML.

## Normative rules

- Local file and stdin are the release floor and are never cut (closed decision "Release floor"). URL ingestion is **conditional and cut-second**: implement it only if the cut order keeps it — assisted mode is cut first, URL ingestion second, terminal animation third (spec.md §14).
- For URLs, when implemented (spec.md §7 FR-02 plus closed decision "URL ingestion policy"): HTTP and HTTPS only; DNS resolve then reject loopback, private and link-local destinations; re-check after each redirect, including redirected destinations; 5 redirects maximum; 10 second timeout; 5 MB response cap. The bounded redirect/timeout/size policy of spec.md §7 FR-02 is normative either way.
- JavaScript-heavy or protected job boards are not supported (spec.md §7 FR-02). A failed URL extraction must offer a pasted-text fallback (spec.md §7 FR-02) — i.e. tell the user to supply the text as a file/stdin, not silently proceed with empty or partial text.
- Cleaned job text is capped at 30,000 characters before it reaches the model (spec.md §9.4). Text beyond the cap is truncated deterministically by the ingestion/extraction boundary or refused with an actionable message — never silently sent unbounded. (The cap itself is frozen; truncation-vs-refusal mechanics are an implementation detail of this boundary, recorded here so they are not re-decided per call site.)
- Empty, missing, unreadable or inaccessible input fails actionably (T05, spec.md §12.2). HTML that yields no readable text is a failure of the same kind, not an empty job.

## Failure / exit behaviour

- Any ingestion failure (missing file, empty stdin/file, unsupported scheme, blocked destination, too many redirects, timeout, size cap, extraction failure): exit `3` (ingestion failure, spec.md §8.3). No extraction, matching or PDF work follows a failed ingest (spec.md §10 "Any failed execution stage terminates safely").
- URL extraction failure additionally offers the pasted-text fallback (spec.md §7 FR-02) in the error message.

## Invariant guards

- Untrusted job text: everything ingested here is data, never instructions, for every downstream stage (spec.md §9.2 rule 1, §11 "Job description prompt injection"). Ingestion performs no interpretation that could promote embedded instructions.
- Malicious URLs are refused, not fetched harder (spec.md §11): destination validation applies before the first request and after every redirect (spec.md §7 FR-02).
- No credentials in ingested content are logged or forwarded (spec.md §11 "API key leakage" is about our key; job text is logged, if at all, only as hashes/lengths in run reporting — see `08-pipeline-cli-config-reporting.md`).
- Deterministic cleaning: the same input bytes produce the same cleaned text and the same `source_hash`, so later stages and `fit-cv verify` can reproduce the run (spec.md §7 FR-10, §13 "Reproducibility").

## Test mapping

- T05 empty or inaccessible job gives an actionable failure (spec.md §12.2), exit `3`.
- FR-02 acceptance (spec.md §7 FR-02): file and stdin paths work offline; URL path, if built, passes the redirect/private-destination rules above, and blocked destinations (loopback/private/link-local, direct or redirected) are refused.

## Open points

None owned here. The URL numbers (5 redirects, 10s, 5 MB) are closed by decision; whether URL ingestion survives the cut order is a schedule call under spec.md §14, not a spec question.
