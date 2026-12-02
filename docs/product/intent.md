# WHY - fit-cv

Derived from `spec.md` and `landscape.md`. Nothing here is new intent.

## Why it exists

- `spec.md 1.1`: "Build an evidence-grounded resume compiler that tailors a candidate's resume to a specific job description without inventing professional experience, qualifications, skills or achievements."
- It exists because the obvious version fails. `landscape.md 3.1` rates the first draft's fact-checking "Severity: Critical": checking that a skill exists in the profile "does not prevent fabricated achievements", and shows a fabricated bullet that passes that check.
- `landscape.md 1`: "Its strongest selling point is not resume generation, but **evidence-backed AI generation with verifiable factual integrity**."
- The rule that follows, `landscape.md 5`: "The LLM never receives authority to modify the original career profile. It can propose changes only to a derived resume, which must pass the verification gate before publication."
- The defining principle, `spec.md 19`: "A resume is compiled from career evidence, not invented from a job description."

## Who it serves

- One person, at a terminal. `spec.md 2`: "The MVP must remain a single-user terminal application." Out of scope there: web dashboard, user accounts, database.
- A candidate with a non-linear history. `spec.md 6.1`: the profile covers "multiple professional roles, employment history, independent projects, freelance work, education, certifications and languages", which is "particularly important for candidates with multidisciplinary experience rather than a single linear career path."
- The author, as his own first user. `landscape.md 12` rates "Personal productivity tool 10/10", "Open-source project 9.5/10", "AI engineering portfolio project 9.3/10", "Standalone paid SaaS 5.5/10", and states: "I would not initially pursue this as a standalone paid SaaS."
- No second user, no shared data, no accounts, no server.

## What changes if it never ships

- The cost stays: every application is tailored by hand or not tailored. `landscape.md` scores personal usefulness "10/10", "Immediate practical value."
- The portfolio loses an artifact. `landscape.md 11` names what this project evidences: AI engineering, AI safety, LLM evaluation, software architecture, data engineering, security engineering, developer experience, QA, performance measurement. `spec.md 16` lists what a public release must carry: README, architecture doc, terminal GIF, sample PDF, benchmark report, CI, lockfile.
- `landscape.md 12`: "For now, the greatest return is personal utility, technical credibility and a publicly demonstrable engineering project."
- Nothing external breaks. No users, no revenue (commercial potential 6.5/10; "Standalone paid SaaS 5.5/10"), no infrastructure (`spec.md 1.3`: local-first, "No database, server, authentication or web application"), no dependents in the workspace.
- The loss is Daniel's alone: a tool he would use, and a piece of evidence he would show.
