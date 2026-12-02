# PREBUILD - fit-cv

The world outside the repo. Pointers only; no secret value, no local home path.

| item | status | answer | owner | date |
| --- | --- | --- | --- | --- |
| Dev box toolchain | closed | Windows box: uv 0.11.26, Python 3.13.14, git 2.54.0. The Linux leg runs on the Arch fleet over ssh. No macOS machine is owned; CI covers that platform | Helm | 2026-12-03 |
| Python runtime | closed | Managed by uv; no system Python required. `uv.lock` is committed and CI runs `uv sync --locked` | Helm | 2026-12-03 |
| Typst compiler | closed | PyPI `typst` 0.15.2 with prebuilt wheels for Windows, macOS and Linux. A compile spike is the first M1 task, before template work | Helm | 2026-12-03 |
| Model access | closed | Google Gemini API. Key read from `GEMINI_API_KEY` in the process environment, supplied by Daniel from the vault at run time, never written to the repo or to a config file | Daniel | 2026-12-03 |
| Model tier | closed | Free tier for the five fictional fixtures. Paid tier for any real career profile, because free-tier terms allow Google to use input to improve its products | Daniel | 2026-12-03 |
| Model prices | closed | Checked 2026-12-03 on ai.google.dev. `gemini-3.5-flash-lite` 0.30 in and 2.50 out per 1M tokens; `gemini-3.8-flash` 0.75 and 3.75 to 2026-12-31, then 1.50 and 7.50 | Helm | 2026-12-03 |
| Package name | closed | `fit-cv`, `fitcv` and `fit-cv-cli` return 404 on PyPI on 2026-12-03, so the name is free. Publishing is out of scope this pass | Helm | 2026-12-03 |
| CI runners | closed | GitHub Actions ubuntu-latest and windows-latest. No secrets in CI; the offline suite runs with a fake model | Helm | 2026-12-03 |
| Network | closed | Outbound HTTPS 443 to generativelanguage.googleapis.com and to job URLs the user supplies. No inbound listener, no hosted service | Helm | 2026-12-03 |
| Fonts | closed | Typst built-ins only; no font download and no third-party font licence | Helm | 2026-12-03 |
| Repository | closed | Not created this pass. The build lives in its own local git repo under `shipwright/incubator/fit-cv/`; an origin appears only when Daniel approves a public push | Daniel | 2026-12-03 |
| Accounts | closed | None beyond Daniel's Google AI Studio account. No cloud host, no database, no third-party API | Daniel | 2026-12-03 |
