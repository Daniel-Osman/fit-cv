# Security documentation — known limitations and privacy considerations

fit-cv is a local-first CLI (§16 of the product specification lists this
document as a release deliverable). This page states how credentials and untrusted input are
handled, and what the known limitations are. It describes the shipped
0.1.1 behaviour, including URL ingestion under the SSRF policy described
below.

## API key handling

- The only credential is `GEMINI_API_KEY`, read from the environment.
  It is never read from config files and never recorded in logs or run
  artifacts (README, Requirements).
- Offline commands (`eval`, `--help`, `apply --dry-run`) need no key and
  make no network calls. The key is only used when you run a live
  command (`score`, `apply`, `eval --live`).

## Privacy posture

- Local-first: no telemetry, no accounts, no database. Profiles, job
  texts and run directories stay on your machine.
- When a live command runs, the job text is sent to the configured
  model provider for extraction. In assisted mode, only the selected
  evidence facts (id + text) are sent for rewrites — identity fields
  (name, email, phone, location), unselected facts and the job text are
  excluded from that step.
- Demo and sample data are fictional (`examples/profile.yaml`,
  `docs/demo.md`, `docs/sample-resume.pdf`). Never use real career data
  in examples you share.

## Untrusted job text

Job descriptions are untrusted input and are treated as data, never as
instructions:

- Extraction uses structured output only; the model is given no tools.
- Extracted requirements must pass a source-quote gate: quoted evidence
  is validated against the exact job text that was sent.
- Deterministic validation (rules E001–E012) checks every claim against
  profile evidence before anything is rendered or published.
- Strict mode is the default: claim text is rebuilt verbatim from
  profile facts, with no generated career claims. Assisted mode is an
  explicit opt-in; rewrites are validated the same way and require
  human approval at the terminal (default answer: No; nothing is
  auto-approved). Assisted output is labelled structurally validated +
  human-reviewed, never presented as factually guaranteed.

## Known limitations

- **URL fetching is SSRF-guarded, with a residual.** `http`/`https` URLs
  only (no userinfo); the host is DNS-resolved and refused unless every
  resolved address is public — loopback, private, link-local and other
  non-global addresses are refused, re-checked after every redirect
  (maximum 5), with a 10 second timeout and a 5 MB streamed response
  cap. Residual: the check resolves the hostname but the connection is
  then made by hostname, so a DNS-rebinding change between check and
  connect is not pinned out. Failures offer the pasted-text fallback
  (local file or stdin).
- **One template, one page.** There is a single built-in Typst resume
  template and output is verified to be exactly one page.
- **Live provider calls can fail transiently.** The provider transport
  is pinned to a single attempt (no retries); a transient provider
  outage surfaces as a sanitized error with exit code 4, and no partial
  results are fabricated.
- **Live eval phrasing variance.** Live model phrasing can score
  differently from the offline fake extractor (recorded:
  `partial_match` live FAIL at coverage 0.500 vs offline-expected
  0.333; expected value not adjusted — see `docs/benchmark.md`).
- **Cost figures are estimates.** `run.json` cost values come from a
  closed per-stage price table; they are not measured billing.

## Reporting bugs

Please file bugs via GitHub issues. There is no monitored security
mailbox — do not post secrets, API keys or real personal data in issues.
