# DISCUSSION - fit-cv

What the plan means, and every fork the critique raised, closed. One row per item; no row is repeated in another file.

| item | status | answer | owner | date |
| --- | --- | --- | --- | --- |
| Chosen stack | closed | Keep `spec.md 4` as written: Python 3.12+, uv, pydantic-ai-slim 2.x, pydantic v2, typer, rich, httpx, trafilatura, PyYAML, typst, pypdf, pytest, ruff. No LangChain, no Docker, no database, no embeddings | Helm | 2026-12-03 |
| Stack candidate check | closed | `star-match` run on 2026-12-03 against the WHAT and WHY. Top hit `ai-job-search-dev/ai-job-search` at 28.4 is a Claude Code skill framework, not a library. Nothing beat the spec stack | Helm | 2026-12-03 |
| Budget and cut order | closed | 10-hour target. On slip, cut in `spec.md 14` order: assisted mode first, then URL ingestion, then terminal animation. Never cut evidence validation, strict mode, PDF verification or the core tests | Daniel | 2026-12-03 |
| Release floor | closed | If M3 runs late: strict mode, local file and stdin, PDF, audit artifacts and the regression tests ship. Assisted mode and URL ingestion move to V1.1 | Daniel | 2026-12-03 |
| Provider and model | closed | Google Gemini through `pydantic-ai-slim` with the google extra, provider id `google-gla`. Default model `gemini-3.5-flash-lite`; `--model` accepts `google-gla:gemini-3.8-flash` | Daniel | 2026-12-03 |
| Cost estimate and price table | closed | One constant table in config: `gemini-3.5-flash-lite` 0.30 in and 2.50 out per 1M tokens; `gemini-3.8-flash` 0.75 and 3.75 to 2026-12-31, then 1.50 and 7.50. Estimate 0.004 per strict run and 0.009 per assisted run | Helm | 2026-12-03 |
| Data tier | closed | Fictional fixtures only on the free tier, because its terms allow Google to use input to improve its products. A real profile runs on the paid tier, which Daniel enables before the first real run | Daniel | 2026-12-03 |
| Design export scope | closed | The Stitch set is the post-MVP portfolio page, filed under `docs/design`. The MVP UI is the terminal plus the Typst PDF; no web surface in this build | Daniel | 2026-12-03 |
| PDF typography | closed | Typst built-in Libertinus for body and headings. No bundled font files and no font download | Helm | 2026-12-03 |
| Matching strategy | closed | Deterministic exact, alias and tag match, no embeddings. The score is documented coverage, never a rejection. Aliases live in the profile | Daniel | 2026-12-03 |
| Semantic checking | closed | No LLM judge. Assisted output is labelled structurally validated and human-reviewed; strict mode carries the guarantee | Helm | 2026-12-03 |
| Test and eval depth | closed | The 20 regression tests T01 to T20 from `spec.md 12.2`, plus the five live fixtures from 12.3. CI runs the offline suite on ubuntu-latest and windows-latest with a fake model | Helm | 2026-12-03 |
| Licence and publish | closed | MIT, `LICENSE` at the root. Public GitHub repository under Daniel-Osman, created 2026-12-03. A PyPI publish stays a separate step Daniel approves; `fit-cv`, `fitcv` and `fit-cv-cli` are free on PyPI on 2026-12-03 | Daniel | 2026-12-03 |
| Python runtime | closed | requires-python 3.12 or newer. The dev box runs 3.13.14; uv provisions 3.12 if a wheel needs it. `uv.lock` is committed | Helm | 2026-12-03 |
| URL ingestion policy | closed | Only if the cut order keeps it: HTTP and HTTPS only, DNS resolve then reject loopback, private and link-local, re-check after each redirect, 5 redirects maximum, 10 second timeout, 5 MB cap | Helm | 2026-12-03 |
| Source quote rule | closed | Collapse whitespace, case-sensitive substring test, shared by extraction validation and rule E012 | Helm | 2026-12-03 |

