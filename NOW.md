# NOW - fit-cv

Index: incubator/fit-cv. Gate passed; public docs-only repo pushed. Next: write `docs/specs/` from the source spec, then M1.

## Status

The gate ran in `shipwright/research/fit-cv/` and printed `PASS` on 2026-12-03: seven files present, sixteen rows in `docs/gate/decisions.md` and twelve in `docs/gate/prebuild.md` all `closed`, and `Verdict: sound` as the last line of `docs/gate/critique.md`. The tree moved here the same day and was filed into `docs/product/`, `docs/gate/` and `docs/design/`.

The gate is path-based, so it does not re-run in this tree. The record travels with the build instead.

The repository is public, MIT, docs only. No code, no profile, no key. The first commit is the filed tree.

Decisions closed, not to be reopened: the `spec.md` stack with no embeddings, a 10-hour target with the cut order in `spec.md` 14, Google Gemini through pydantic-ai, strict mode as the guarantee, MIT with the public repo now and PyPI later, and the Stitch set as the post-MVP portfolio page.

## Next

The spec pass: turn `docs/product/source/spec.md` into `docs/specs/SPEC-map.md` plus one spec per capability, with the guarded facts read from the source and open points carried to `docs/gate/decisions.md`.

Then M1: uv project, profile schema and fictional fixture, Typst compile spike first, CLI shell.

## Verified

- 2026-12-03: gate `PASS` in the research tree, before the move.
- 2026-12-03: layout re-checked after the move; source tree removed, no file left behind.
- 2026-12-03: public GitHub repository created and the filed tree pushed.
