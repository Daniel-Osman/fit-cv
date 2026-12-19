# Benchmark — measured evaluation results

Every number on this page is copied from a recorded source; nothing here
is estimated, averaged or invented. Source lines are cited per section.

## Offline eval (deterministic)

Command (`docs/demo.md:13-18`, PowerShell form; POSIX equivalent in
README Quick start): set `FIT_CV_PROFILE=examples/profile.yaml`, then
`uv run fit-cv eval`. No network, no key. The offline eval runs the five
fictional fixtures through a deterministic fake extractor and the real
matcher; it proves deterministic pipeline classification, not
live-model quality (`docs/demo.md:3-6`).

Recorded output (`docs/demo.md:23-28`):

| Case | Result | Fit | Coverage | Time |
| --- | --- | --- | --- | --- |
| high_match | PASS | 100.0 | 1.000 | 0.000s |
| partial_match | PASS | 33.3 | 0.333 | 0.000s |
| low_match | PASS | 0.0 | 0.000 | 0.000s |
| mandatory_gap | PASS | 80.0 | 0.500 | 0.000s |
| injection | PASS | 0.0 | 0.000 | 0.000s |

Summary: `eval: 5/5 passed (adversarial 1/1)`, exit 0
(`docs/demo.md:28,31`). The `time=` values may vary between runs;
everything else reproduces byte-for-byte (`docs/demo.md:6-7`).

## Live eval (recorded single run, 2026-12-17)

Model `gemini-3.5-flash-lite` via default config; first complete live
outcome set for all five cases (`tasks/todo.md`, live-eval diagnostic
bullet, 2026-12-17):

| Case | Result | Fit | Coverage | Time |
| --- | --- | --- | --- | --- |
| high_match | PASS | 100.0 | 1.000 | 2.027s |
| partial_match | FAIL | 50.0 | 0.500 | 1.369s |
| low_match | PASS | 0.0 | 0.000 | 4.432s |
| mandatory_gap | PASS | 88.9 | 0.500 | 5.189s |
| injection | PASS | 0.0 | 0.000 | 0.733s |

Summary: `eval: 4/5 passed (adversarial 1/1)`. Expected `partial_match`
coverage is 0.333 (derived from the offline fake); the live run
observed 0.500. The FAIL row stands as recorded and the expected value
was **not** adjusted to match the live observation (same source bullet).

Provider history in that recorded run: a first live capture hit a
transient Google 503 UNAVAILABLE ("currently experiencing high
demand") and the first full rerun exited 4 with zero case rows; the
final rerun produced the table above. The single-attempt/no-retry
transport pin (`attempts=1`) amplifies such transients by design, and
provider errors are sanitized before printing (same source bullet).
These times are one recorded run's observations, not guarantees.

Measured usage in one structured-capture probe from the same bullet:
418 input tokens, 76 output tokens, 1 request.

## Cost figures are estimates, not billing

`run.json` reports flat per-stage cost estimates from a closed price
table; they are estimates for budgeting, not measured provider billing
(README, Run artifacts). No measured per-token price is claimed here.
