# fit-cv

A local-first Python CLI that compiles a one-page resume from a YAML career
profile and a job description. Every bullet traces to a career fact: the
model extracts and (in assisted mode) proposes, deterministic code validates
against the profile evidence, Typst renders the PDF, and the rendered PDF is
verified before anything is published.

## Requirements

- Python >= 3.12 (3.13 pinned in `.python-version`), managed with [uv](https://docs.astral.sh/uv/).
- `GEMINI_API_KEY` in the environment — only for live extraction
  (`score`, `apply`, `eval --live`). Offline commands (`eval`, `--help`,
  `apply --dry-run`) need no key and make no network calls. The key is never
  read from config files or recorded in any artifact.

## Quick start (offline, no key)

```bash
uv sync --frozen
uv run fit-cv --help
```

Point the CLI at the fictional example profile — run the setting for your
shell, then `eval`:

POSIX:

```bash
export FIT_CV_PROFILE=examples/profile.yaml
uv run fit-cv eval
```

PowerShell:

```powershell
$env:FIT_CV_PROFILE = "examples/profile.yaml"
uv run fit-cv eval
```

Either shell can then run the apply dry-run (explicit `--profile`, no key):

```bash
uv run fit-cv apply tests/fixtures/eval/high_match.txt --profile examples/profile.yaml --dry-run
```

See [docs/demo.md](docs/demo.md) for a recorded offline run.

## Commands

| Command | What it does |
| --- | --- |
| `fit-cv init` | Preview only: prints the resolved configuration and what would be created. Writes nothing in this slice. |
| `fit-cv score <source>` | Analyse job fit (extract + match + score) without creating a PDF. Needs `GEMINI_API_KEY` for extraction. |
| `fit-cv apply <source>` | Generate and verify a resume, publishing one isolated run directory per successful run. Needs `GEMINI_API_KEY` for extraction. |
| `fit-cv verify <run-dir>` | Revalidate a previous run directory against its stored hashes (profile edit, artifact tampering, and PDF readability are all detected). |
| `fit-cv eval` | Run the five-case evaluation suite. Offline by default (deterministic fake extractor, no secrets); `--live` runs the same fixtures through the real model and requires `GEMINI_API_KEY` (exits 2 with an actionable message when absent). |

`<source>` is a local file path, `-` for stdin, or an `http(s)` URL
fetched under the SSRF-guarded policy described in
[SECURITY.md](SECURITY.md) (public addresses only, re-checked after
each redirect, 10s timeout, 5 MB cap).

## Modes

- **Strict (default):** claim text is rebuilt verbatim from profile facts
  (`modified=false`); the summary is omitted; no generated career claims.
- **Assisted (`--mode assisted`):** an explicit opt-in. Rewrites are proposed
  by the model, validated against the evidence, and approved at the terminal
  (default answer is No; nothing is auto-approved). Assisted output is
  labelled **structurally validated + human-reviewed** — never presented as
  factually guaranteed.

## Run artifacts

Each successful `apply` publishes `<output>/<job-slug>-<hash>/` containing
exactly six files:

- `resume.pdf` — the verified one-page resume
- `resume.json` — rendered resume data, tailored CV, kept claims, dropped evidence ids, profile/source hashes
- `fit-report.md` — fit score, coverage, per-requirement matches, mandatory gaps
- `audit.json` — evidence-audit result (violations, warnings, coverage)
- `run.json` — run report (`run_id`, `status`, `model`, `duration`, `usage`, `estimated_cost`); cost figures are estimates from a closed price table, not billing guarantees
- `job.json` — extracted job spec, profile/source hashes, profile path, and SHA-256 digests of the other artifacts

Failed runs publish nothing: rendering happens in staging, the PDF must pass
the ATS readiness checks (extraction, one page, headings, contact details,
metrics, claim texts) before publish, and any failure cleans up and leaves
prior runs untouched.

## Configuration and exits

Configuration resolves CLI option > environment (`FIT_CV_MODEL`,
`FIT_CV_PROFILE`, `FIT_CV_OUTPUT`, `FIT_CV_MODE`, `FIT_CV_MAX_REQUESTS`,
`FIT_CV_MAX_RETRIES`, `FIT_CV_TIMEOUT_SECONDS`, `FIT_CV_MAX_COST_USD`) >
defaults (model `google-gla:gemini-3.5-flash-lite`, profile
`data/profile.yaml`, output `output/`, mode `strict`).

Exit codes: `0` success, `1` unexpected error, `2` configuration/profile,
`3` ingestion, `4` AI provider failure, `5` evidence audit failure,
`6` render/PDF verification failure, `7` request/cost budget exhausted
(budget is checked before any additional request).

## Development

```bash
uv sync --frozen
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

CI (`.github/workflows/ci.yml`) runs exactly those commands on Ubuntu and
Windows with no secrets. The fictional example profile lives at
`examples/profile.yaml`; eval fixtures at `tests/fixtures/eval/`.

## Demo, sample and further docs

- [docs/demo.gif](docs/demo.gif) — short terminal demo of the offline
  workflow (recorded commands; see `docs/demo.md` for the transcript).
- [docs/sample-resume.pdf](docs/sample-resume.pdf) — generated one-page
  sample resume from the fictional example profile.
- [SECURITY.md](SECURITY.md) — key handling, privacy posture and known
  limitations.
- [docs/benchmark.md](docs/benchmark.md) — measured evaluation results
  with sources.
