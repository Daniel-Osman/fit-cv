# NOW - fit-cv

Index: incubator/fit-cv. Gate passed; public docs-only repo pushed. Spec pass done 2026-12-16 (docs only, still no code). Next: M1 per `tasks/todo.md`.

## Status

The gate ran in `shipwright/research/fit-cv/` and printed `PASS` on 2026-12-03: seven files present, sixteen rows in `docs/gate/decisions.md` and twelve in `docs/gate/prebuild.md` all `closed`, and `Verdict: sound` as the last line of `docs/gate/critique.md`. The tree moved here the same day and was filed into `docs/product/`, `docs/gate/` and `docs/design/`.

The gate is path-based, so it does not re-run in this tree. The record travels with the build instead.

The repository is public, MIT, docs only. No code, no profile, no key. The first commit is the filed tree.

Spec pass done 2026-12-16 (uncommitted): `docs/specs/SPEC-map.md` plus eight capability specs (`01-*.md` to `08-*.md`) derived from the frozen spec, an M1-only ledger in `tasks/todo.md`, and four `open` rows appended to `docs/gate/decisions.md` (partial-match criteria, whether the FR-04 example weights are normative, strict-summary construction vs omission, section-selection/overflow ranking). Still no code.

Decisions closed, not to be reopened: the `spec.md` stack with no embeddings, a 10-hour target with the cut order in `spec.md` 14, Google Gemini through pydantic-ai, strict mode as the guarantee, MIT with the public repo now and PyPI later, and the Stitch set as the post-MVP portfolio page.

## Next

M1, per `tasks/todo.md`: M1-1 Typst compile spike (in flight, first M1 task, folding in its minimal compile setup), then uv project scaffold, profile schema + fictional fixture, CLI shell, Typst template (gated on the spike passing). Daniel to answer the four `open` rows in `docs/gate/decisions.md` (2026-12-16) — none blocks M1; partial-match/weights gate M2 scoring, overflow ranking gates M4 rendering.

## Verified

- 2026-12-03: gate `PASS` in the research tree, before the move.
- 2026-12-03: layout re-checked after the move; source tree removed, no file left behind.
- 2026-12-03: public GitHub repository created and the filed tree pushed.
- 2026-12-16: spec pass — `docs/specs/SPEC-map.md` + 8 capability specs covering FR-01..FR-10, E001..E012, T01..T20, M1..M5; M1 ledger in `tasks/todo.md`; 4 open rows appended to `docs/gate/decisions.md`. Docs only, still no code; frozen-tree diff empty.
