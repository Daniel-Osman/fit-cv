# fit-cv - project conventions

Deck rules in `../../AGENTS.md` apply. This file adds only what is local.

- **The source copies are frozen.** Everything in `docs/product/source/` is read-only input. A correction is a new row in `docs/gate/decisions.md`, never an edit to a copy.
- **Evidence is the only source of claims.** Every resume bullet references a `fact_id` from the profile. Strict mode rebuilds the text from the fact; a model never writes a bullet that reaches the PDF unapproved (`docs/product/source/spec.md` 6.4, FR-05).
- **Strict is the default.** Assisted mode is opt-in, labelled structurally validated and human-reviewed, and never described as factually guaranteed (`spec.md` FR-06).
- **The score is coverage.** It never rejects a job automatically, and it never claims a probability of an interview (`spec.md` FR-04).
- **Cut in the recorded order.** Assisted mode first, then URL ingestion, then terminal animation. Evidence validation, strict mode, PDF verification and the core regression tests are never cut (`spec.md` 14, `docs/gate/decisions.md`).
- **The design is filed, not built.** `docs/design/` is the approved UI for the post-MVP portfolio page. This build has no web surface; the MVP UI is the terminal and the Typst PDF.
- **Keys come from the environment.** `GEMINI_API_KEY` only, never a config file, never a log, never the repo. Real career data runs on the paid tier (`docs/gate/prebuild.md`).
- **Nothing is published without Daniel.** No push, no PyPI, no release. MIT is the licence; the publish step is separate.
- **Test tier: incubator.** Critical-path tests. The evidence gate, the approval path and the profile loader sit at the top tier regardless of stage.

## Publishing (dual-publish)

- This private repo is the source of truth; `Daniel-Osman/fit-cv` on GitHub is a derived, squashed one-way export — never the reverse.
- Export config lives in `publish.json`; the engine is `scripts/publish-public.py` (thin wrappers `publish-public.ps1` / `publish-public.sh`). Dry-run by default; `--push` only in an approved non-setup run.
- Re-running `/dual-publish shipwright/incubator/fit-cv` reuses `publish.json` (mode=setup only when it is absent).
- The private branch (`master`) and its commits are NEVER pushed to the public remote (`origin` is the public URL).
