# PLAN-CRITIQUE - fit-cv

Critique of `spec.md` and `landscape.md`, checked against what Daniel answered on 2026-12-03. Stack candidates are listed here; the chosen stack row lives in `decisions.md`.

## 1. What is being built

A Python CLI that turns a YAML career profile plus a job description into a one-page Typst PDF, where every bullet traces to a career fact. `spec.md 1.3` splits the work in two: AI proposes, deterministic code validates. Two model calls at most (`spec.md 9.1`), five commands (`spec.md 8.1`), local files only.

## 2. Assumptions

| # | Assumption | Holds | Evidence |
| --- | --- | --- | --- |
| A1 | Evidence IDs stop fabrication in strict mode | Yes | Strict mode rebuilds each claim from the source fact (`spec.md 6.4`, rule E009); no model text reaches the PDF |
| A2 | Evidence IDs stop fabrication in assisted mode | Partly | `spec.md 6` FR-06 admits deterministic checks "cannot fully establish semantic equivalence"; the exit is human approval plus the label structurally validated, not a guarantee |
| A3 | One human reading the diff catches the rest | Partly | 8 to 12 bullets is a readable diff; the reader is also the author of the facts, so the check is genuine, not ceremonial |
| A4 | Match without embeddings is enough | Partly | Alias and tag overlap score coverage; unseen phrasing reads as unknown. Accepted for the MVP, and the score never rejects |
| A5 | One page always fits | Partly | `spec.md` FR-08 fails loudly instead of shrinking type; one page is a property of selection, not of the template |
| A6 | 10 hours covers P0 | No | 12 modules, 20 regression tests, Typst template, SSRF-safe fetch, budget accounting, eval harness, CI, release assets. Estimate 16 to 20 hours. Control: the cut order in `spec.md 14`, closed in `decisions.md` |
| A7 | The Typst wheel installs and compiles on Windows, macOS and Linux | Untested | `typst` 0.15.2 ships prebuilt wheels; the M1 gate must compile a sample PDF before the template counts as done |
| A8 | `trafilatura` reads job boards | No | JavaScript boards and protected boards fail, as `spec.md` FR-02 already states; the fallback is pasted text |
| A9 | Cloud model plus local-first stays private | Partly | Identity is stripped (`spec.md 11`), but achievements and employer names leave the machine. Free-tier Gemini input may be used to improve Google products (pricing page, 2026-12-03); a real profile needs the paid tier |
| A10 | The name `fit-cv` is free on PyPI | Yes | 404 for `fit-cv`, `fitcv` and `fit-cv-cli` on 2026-12-03 |
| A11 | The Stitch export is the product UI | No | It is a three-route website; `spec.md 2` excludes a web app. Parked as the post-MVP portfolio page |
| A12 | One provider adapter via pydantic-ai is enough | Yes | Two structured operations, no tools; pin `pydantic-ai-slim` 2.x, since 0.x tutorials no longer apply |

## 3. Feasibility

### Time

| Milestone | `spec.md 14` | Estimate | What is really in it |
| --- | --- | --- | --- |
| M1 Foundation | 2h | 2h | Schema, fixtures, CLI shell, Typst spike first |
| M2 Extraction and matching | 2h | 3h | Ingest (text first), one structured call, scoring, evidence ranking |
| M3 Tailoring and guardrails | 2h | 4h | Strict assembly, assisted rewrite, 12 rules, diff, approval, fallback |
| M4 Pipeline and PDF | 2h | 3h | CLI wiring, render, pypdf checks, artifacts, run report |
| M5 Tests and release | 2h | 4h | 20 tests, 5 fixtures, CI, README, GIF, benchmark |
| Total | 10h | 16h | |

The gap sits in M3 and M5, where the guardrails and the evidence live. Under the cut order the strict-only floor lands near 11 to 12 hours: strict mode, local file and stdin, PDF, audit, tests. That floor is credible at 10 hours; the full P0 is not.

### Money

Per run at Gemini prices checked 2026-12-03: extraction is about 8k tokens in and 600 out on `gemini-3.5-flash-lite`, roughly $0.004. An assisted rewrite adds about 8k in and 1.2k out, roughly $0.005. So an assisted run costs about $0.009 and a strict run about $0.004, both under the $0.01 target. Five live fixtures cost about $0.03. Repo, CI and fonts are free. Total project spend stays under $1.

### Skill

Python, pydantic and CLI work are Daniel's home ground. Typst and pydantic-ai are new; the M1 spike covers Typst and the first extraction call covers pydantic-ai. The one unfamiliar area with a security edge is SSRF hardening, and URL ingestion is the second item in the cut order.

## 4. Scope against real outcome

The outcome that matters, per `landscape.md 12`: a resume Daniel actually sends, and a portfolio artifact. The test is one real posting, one command, a PDF and a fit report he trusts. Strict mode plus local text reaches that by M4. Assisted rewriting improves wording, and URL ingestion removes a paste; neither changes whether the outcome exists.

The design export does not serve that outcome. It dresses a product that has no web surface yet, and `spec.md 2` excludes a web dashboard. It is the case-study page for after the CLI works.

## 5. Work order and hidden dependencies

The order stays M1 to M5 as written, with three changes.

1. Typst spike inside M1, not M4. If the wheel fails, the single-install promise in `spec.md 1.4` fails with it and the template plan changes. Thirty minutes, first.
2. The model adapter must be injectable from M2. Every offline test (T04, T15, T20 and `fit-cv eval`) depends on a fake; reaching for the provider directly pushes the test work into M5, where there is no room.
3. A price table before `--max-cost`. `spec.md 8.2` promises a budget; without a constant per model the flag is decoration.

Hidden dependencies:

| ID | Dependency | Why it bites |
| --- | --- | --- |
| H1 | Evidence IDs frozen before fixtures | `fact_*`, `skill_*` and `schema_version: 1` are referenced by tests, profile and audit; changing the scheme later touches every test |
| H2 | One `source_quote` rule | The quote must be found in the ingested text; decide collapse-whitespace, case-sensitive substring once in `matching.py` and reuse it for rule E012 in `verify.py` |
| H3 | Hashes in artifacts | `fit-cv verify <run-dir>` needs profile and job hashes in `resume.json` and `job.json` from the first render (`spec.md` FR-10) |
| H4 | SSRF guard | httpx resolves at connect time; blocking private ranges needs resolve-then-check before the request and again after each redirect. One helper, one test, about 1.5h |
| H5 | stdin on Windows | `cat job.txt | fit-cv apply -` is POSIX; docs and tests need `Get-Content job.txt | fit-cv apply -` or a file argument |
| H6 | Typst fonts | Built-ins only (Libertinus, New Computer Modern); bundling Geist and Newsreader adds files, licences and a font path on three platforms for no product gain |
| H7 | pydantic-ai 2.x | Provider extra `google`, model string `google-gla:<model>`, usage read from the response; check the live API in the first call, not from memory |
| H8 | CI has no key | `pytest` runs with a fake model; `fit-cv eval --live` is manual and local |

## 6. Failure modes

| ID | Failure | Severity | Detection | Response |
| --- | --- | --- | --- | --- |
| F1 | A rewritten claim drifts past the rules | Critical for the product promise | Manual read of the diff; rule E003 catches numbers only | Assisted is opt-in, labelled and approved; strict stays the default |
| F2 | Typst wheel missing on one platform | High | M1 compile | Pin the version; if a wheel is missing, ship the Typst CLI as a documented prerequisite and say so in the README |
| F3 | 10-hour overrun | High | Milestone gate per `spec.md 14` | Cut in the recorded order; strict plus text plus PDF is the floor |
| F4 | Private profile or key committed | High, one-way | `git status` before the first commit; `.gitignore` covers `data/`, `output/` and the environment file | Fictional `examples/` only; no real profile in the repo, ever |
| F5 | SSRF or path traversal from a URL | Medium | Tests for loopback, private ranges and redirects | Resolve-then-check, 5 MB cap, 10 s timeout, sanitized output dir |
| F6 | Prompt injection through the job text | Medium | `injection.txt` fixture | No tools, untrusted-data prompt, rule E012 on quotes |
| F7 | PDF overflow silently truncates | Medium | pypdf page count and text compare | FR-08 fails loudly instead |
| F8 | `--max-cost` is decoration | Low | T20 | Price constant plus a request counter that reads it |
| F9 | Fit score read as a rejection | Low | Report copy | States coverage, not probability (`spec.md` FR-04) |
| F10 | Portfolio site work eats the build | Medium | Scope check at M5 | It is parked, and the gate names it |

## 7. Effort and cost

Engineering 16 to 20 hours at the estimate above, or 11 to 12 hours for the strict-only floor. Compute cost once: under $1. Ongoing cost per application: about $0.01. Maintenance: one dependency bump per quarter, no infrastructure, no server.

## 8. Alternatives and why they lost

| Alternative | Why it lost |
| --- | --- |
| Fork or wrap an existing tool | `star-match` on 2026-12-03 ranks `ai-job-search-dev/ai-job-search` first at 28.4, a Claude Code skill framework rather than a library with evidence IDs. `landscape.md 4` lists four close competitors; none exposes deterministic evidence validation, and `landscape.md 12` says "Do not fork a larger resume platform for a project of this size." |
| Web app or dashboard | Needs auth, hosting and a frontend; `spec.md 2` excludes it and the budget has no room. The design export is the post-MVP page |
| Multi-agent orchestration | `landscape.md 3.2` removes the three agents; two structured calls are cheaper and testable |
| Embeddings or vector search | A second model call and a store for recall the alias list covers at this size. Deferred (`spec.md 17`) |
| An LLM judge for semantics | Doubles cost and trades a deterministic answer for a probabilistic one; manual labels suffice (`spec.md 12.4`) |
| Free-tier Gemini for everything | Allowed only for fictional fixtures; the terms permit Google to use free-tier input to improve its products. A real profile needs the paid tier |
| Import an existing CV (PDF or DOCX) | A parsing project of its own; deferred to V1.1 (`spec.md 17`) |

## 9. Open questions raised, now closed

Five forks, answered by Daniel on 2026-12-03 and recorded in `decisions.md` and `prebuild.md`:

1. Budget and cut order: 10-hour target, cut in the order written in `spec.md 14`.
2. Provider and model: Google Gemini, one adapter.
3. The design export: post-MVP portfolio page, not the product UI.
4. Release and licence: MIT, local repo, public publish later on approval.
5. Matching without embeddings: accepted for the MVP.

Each has a closed row. No builder question is left open.

## 10. Assessment

The plan is buildable as written, with one control: the cut order must be applied at the M3 gate, not discovered at M5. The architecture is sound because the promise sits in deterministic code, where it can be tested. The scope is honest because the floor is defined. The risk is concentrated in the rewrite path, which is opt-in and off by default.

Two things the inputs state that must not soften in the build: assisted output is structurally validated and human-reviewed, never guaranteed; and a fit score measures documented coverage, never the probability of an interview.

Verdict: sound
