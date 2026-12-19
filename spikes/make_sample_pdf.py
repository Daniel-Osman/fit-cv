"""Generate docs/sample-resume.pdf: one-page sample from the fictional profile.

Throwaway spike (not shipped code): runs the real strict path offline —
examples/profile.yaml -> fake_extract (deterministic lexicon extractor,
fit_cv.eval) -> match_requirements -> assemble_strict -> verify_cv
(E001-E012) -> render_audited_resume (Typst, one page, FR-09 verified).

Regenerate: uv run python spikes/make_sample_pdf.py
"""

import hashlib
from pathlib import Path

from fit_cv.eval import fake_extract
from fit_cv.matching import match_requirements
from fit_cv.pipeline import assemble_strict
from fit_cv.profile import load_profile
from fit_cv.render import render_audited_resume
from fit_cv.verify import verify_cv


def main() -> None:
    profile = load_profile("examples/profile.yaml")
    text = Path("tests/fixtures/eval/high_match.txt").read_text(encoding="utf-8")
    spec = fake_extract(text, hashlib.sha256(text.encode("utf-8")).hexdigest())
    fit = match_requirements(profile, spec)
    cv = assemble_strict(profile, fit)
    audit = verify_cv(profile, cv, job_spec=spec, cleaned_text=text)
    print("audit violations:", audit.violations)
    outcome = render_audited_resume(profile, cv, audit, "docs/sample-resume.pdf")
    print("rendered:", outcome)


if __name__ == "__main__":
    main()
