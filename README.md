# fit-cv

A local-first Python CLI that compiles a one-page resume from a YAML career profile and a job description. Every bullet traces to a career fact. AI proposes; deterministic code validates; Typst renders the PDF and `pypdf` checks that the text survives.

The product rule, from `docs/product/source/spec.md` 19: "A resume is compiled from career evidence, not invented from a job description."

## Where things live

| Path | What |
| --- | --- |
| `docs/product/intent.md` | Why it exists, who it serves, what changes if it never ships |
| `docs/product/source/spec.md` | Daniel's product and technical spec, v1.0, frozen |
| `docs/product/source/landscape.md` | The review that shaped the spec, frozen |
| `docs/product/source/soruce.md` | Provenance: two ChatGPT conversation links |
| `docs/product/source/stitch-fit-cv-design-system.zip` | Design export, original archive, frozen |
| `docs/gate/critique.md` | Assumptions, feasibility, failure modes, alternatives, verdict |
| `docs/gate/decisions.md` | 16 closed decisions on stack, scope, provider, release, plus 4 open spec-pass questions (2026-12-16) |
| `docs/specs/` | Implementable capability specs derived from the frozen spec: `SPEC-map.md` traceability map plus `01-*.md` to `08-*.md`, one per capability |
| `docs/gate/prebuild.md` | 12 closed rows on the world outside the repo |
| `docs/design/design-system.md` | The approved style guide |
| `docs/design/screens/` | The approved screens, 9 pages |

`docs/specs/` holds the capability specs (written 2026-12-16 from the frozen spec, docs only). `tasks/todo.md` is the M1 ledger; later milestones are ledgered there as they start.

## Status

Stage: incubator. Pre-build gate PASS on 2026-12-03. No code.

The seven gate files were present, all 16 decision rows and 12 prebuild rows were `closed`, and the last line of the critique was `Verdict: sound`. The tree then moved here from `shipwright/research/fit-cv/` and was filed on the same day. Record: `NOW.md`.

Build order and the cut order live in `docs/gate/decisions.md`. Read the working stack there, not here.

## The design

The Stitch export describes a three-route marketing site (`/`, `/architecture`, `/docs`) for the finished product. It is the post-MVP portfolio page, not this build's UI. The MVP UI is the terminal plus the Typst PDF; the PDF uses Typst built-in fonts, not the site's Geist and Newsreader.

One break in the export: `design-system.md` names component files under `components/`, which the archive does not contain. The component markup lives inside `screens/01-foundations-components.html`.
