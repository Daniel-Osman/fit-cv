# Design decisions — fit-cv front door

| Date | Decision | Source |
|---|---|---|
| 2026-12-20 | Stitch project 3483091459019808 approved by Daniel ("look exactly as it") — rebuild `site/index.html` + `site/styles.css` to that design. Contract source: designer extraction in `C:\Users\daniel\AppData\Local\Temp\opencode\fitcv-stitch-20261220\` (9 screens: 01 Foundations, 02 Wireframes, 03 Hero & Manifesto, 04 Interactive Studio, 05 Artifact X-Ray, 06 Guardrails/Benchmarks/Footer, 07 Motion/Edge States, 08 Responsive & A11y, 08B Flagship Mobile; Stitch PNG artifacts were empty, so screens were rendered locally from CLI-exported HTML and eyeballed). Real-fact mapping applied: v0.1.1 + `pip install fit-cv==0.1.1`, Alex Smith fictional, benchmark values from `docs/benchmark.md` (partial_match live FAIL 0.500 vs expected 0.333, not adjusted), exit codes 0–7, no invented scores/costs/weights; Interactive Studio (04) included with recorded fixture numbers only; mobile type sizes per design-system tokens (32/38 hero, 28/34 section); Limitations/quickstart/exit-strip/demo-dialog keep current composition (no Stitch hi-fi screen). | Daniel approval 2026-12-20; `helm/designer` extraction ses_d6b01baf5ffeBD5NnBsbjQnJ1j |

## Daniel notes — front door, 2026-12-20

Recorded verbatim in substance, attributed to Daniel, kept safe per his standing note below. Each was acted on in the front-door revision sequence (spacing pass → Stitch rebuild → GIF/terminal revisions → scrollbar/shake/playback fixes).

- Design feels heavy and squeezed; not enough spacing (spacing pass, later superseded by the Stitch rebuild).
- Stitch project 3483091459019808 is the design: "I want my project to look exactly as it" (approval row above already recorded — kept, not duplicated).
- Remove the GIF and the play button; let the session Terminal Preview do the job; pure code, no GIF. Clarified target: the existing `#commands` `.cmd-split .cmd-preview` (a separate added session section was wrong → undone).
- Scrollbar on cmd-preview: remove it / make it nicer; finally: no white bar anywhere — thin and transparent.
- Interface shakes on horizontal scroll — fix that too.
- Terminal preview must play when the user lands on it, for once (play-once; reliability/replay amendment applies).
- Highlighted inline code text is not clear — fix contrast.
- Standing: "make sure this design reflects exactly what we offer; if there is something that we don't offer, or something that we offer differently, please escalate" + "record every note I say to keep it safe."

Escalation decisions (2026-12-20, Daniel, via Helm question set following the fact audit of the front door):

- Rename: hero button "Inspect live compiler ↓" → "Inspect the sample artifact ↓" (it anchors to `#artifact`, the static fictional sample X-Ray — the page runs no compiler). Attributed to Daniel, 2026-12-20.
- Gate qualifier: proof-strip centre gate miniature (steps `[ OK ]` / `[ PASS ]` / `[ READY ]`) gets a small "Recorded sample" tag adjacent to it, so it cannot be read as a current run outcome. Attributed to Daniel, 2026-12-20.
- SECURITY scope: `SECURITY.md` scope statement updated from shipped 0.1.0 behaviour only to shipped 0.1.1 behaviour including URL ingestion under the SSRF policy the document describes (scope line only; security claims unchanged). Attributed to Daniel, 2026-12-20.
