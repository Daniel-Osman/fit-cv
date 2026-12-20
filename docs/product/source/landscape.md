# **fit-cv — Project & Technical Specification Review**

**Overall rating: 8.2/10 — Strong GO, with architectural revisions.**

This is a well-scoped project that solves a practical problem, demonstrates applied AI engineering, and avoids unnecessary infrastructure. Its strongest selling point is not resume generation, but **evidence-backed AI generation with verifiable factual integrity**.

Given your current job-search goals and portfolio strategy, this is also a project you can immediately benefit from personally rather than building exclusively for demonstration purposes.

## **1. Project scorecard**

Problem relevance

9.5/10

Personal usefulness

10.0/10

Technical stack

9.0/10

Architecture

7.5/10

Portfolio value

8.5/10

Scope management

9.5/10

Development feasibility

8.0/10

Reliability and guardrails

6.5/10

Market differentiation

7.0/10

Commercial potential

6.5/10

**Overall score**

# **8.2/10**

The biggest weakness in the current specification is that it claims to guarantee factual accuracy, but its proposed verification mechanism cannot actually guarantee it. Fixing that would significantly increase the project's engineering credibility.

## **2. Technical stack review**

Your stack is appropriate for a lightweight CLI. I would retain almost everything.

| Technology         | Rating | Decision                          |
| ------------------ | ------ | --------------------------------- |
| `uv`               | 10/10  | Keep                              |
| `pydantic-ai-slim` | 9/10   | Keep, simplify agent architecture |
| `typer`            | 10/10  | Keep                              |
| `rich`             | 10/10  | Keep                              |
| `trafilatura`      | 8/10   | Keep, support manual fallback     |
| `typst`            | 9.5/10 | Keep                              |
| `pypdf`            | 8/10   | Keep, correct verification claims |
| `pytest`           | 10/10  | Keep                              |
| `PyYAML`           | 9/10   | Add for profile loading           |
| `ruff`             | 10/10  | Add for linting and formatting    |

Pydantic AI supports structured outputs, provider-specific lightweight installations and model usage limits, making it particularly suitable for this project. Typst also provides native Python bindings for PDF compilation without browser infrastructure.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://pydantic.dev\&sz=32)

Pydantic Docs+2



**Stack rating after changes: 9.5/10.**

You do not need LangChain, LangGraph, a vector database, Docker, Redis, embeddings or a dedicated observability server.

## **3. Critical flaws in the current specification**

### **3.1. The fact-checking system is insufficient**

**Severity: Critical**

Checking whether a skill exists in `profile.yaml` does not prevent fabricated achievements.

For example:

Original career fact

Built 3 REST APIs using FastAPI and SQL.

**Fabricated AI output**

Led a team of 5 engineers to build 12 enterprise REST APIs using FastAPI and SQL.

Current skill validation

PASS

Actual factual integrity

FAIL

**Acceptable tailored output**

Developed 3 REST APIs with FastAPI and SQL.

The fabricated output passes because all the technical skills exist in the original profile.

**Solution: Evidence-linked generation.**

Assign an immutable ID to every career fact.

```
experience:
  - id: exp_001
    role: Software Intern
    company: Acme Labs
    achievements:
      - id: fact_001
        text: "Built 3 REST APIs using FastAPI and SQL."
        skills: ["FastAPI", "SQL"]
        metrics:
          api_count: 3

      - id: fact_002
        text: "Cut database load time by 35% with indexes."
        skills: ["SQL", "Database Optimization"]
        metrics:
          load_time_reduction_pct: 35
```

Require every generated bullet to reference its supporting evidence:

```
{
  "text": "Developed 3 REST APIs with FastAPI and SQL.",
  "evidence_ids": ["fact_001"],
  "matched_requirements": ["REST APIs", "SQL"]
}
```

Python should validate evidence references, approved skills, metrics, employers, job titles and dates.

Evidence IDs alone do not prove semantic accuracy. For the strongest factual protection, offer a strict mode where the AI only selects and reorders approved facts, without rewriting them.

This should become the project's signature feature.

### **3.2. Three agents are unnecessary**

**Severity: High**

Your workflow is a deterministic pipeline, not a problem requiring autonomous multi-agent collaboration.

| Responsibility         | Original      | Recommended           |
| ---------------------- | ------------- | --------------------- |
| Requirement extraction | Scorer agent  | Structured LLM output |
| Fit scoring            | Scorer agent  | Python                |
| Bullet selection       | Drafter agent | Deterministic ranking |
| Resume rewriting       | Drafter agent | Structured LLM output |
| Fact verification      | Auditor agent | Python                |
| Semantic verification  | Auditor agent | Optional LLM review   |
| PDF generation         | Python        | Python                |

Use AI where language understanding is necessary and conventional code everywhere else.

This reduces inference requests, latency, costs and failure points.

### **3.3. The 50% rejection threshold is arbitrary**

**Severity: High**

A candidate could match only half of a job's requirements while still being qualified enough to apply.

Conversely, someone might match 90% but lack a mandatory professional certification.

Introduce weighted requirements instead.

| Requirement category      | Suggested weight |
| ------------------------- | ---------------- |
| Required technical skills | 40%              |
| Relevant responsibilities | 25%              |
| Experience and seniority  | 20%              |
| Preferred qualifications  | 10%              |
| Domain familiarity        | 5%               |

Treat genuine mandatory qualifications separately.

Example job match

# **76/100**

Good fit

Technical skills

85%

Responsibilities

80%

Experience

65%

Preferred qualifications

60%

Domain familiarity

60%

&#x20;Python, SQL, REST APIs

&#x20;Missing Kubernetes experience

No mandatory blockers identified. Proceed with tailoring.

These weights are proposed heuristics, not validated hiring probabilities. Missing evidence should also be distinguished from confirmed missing qualifications.

Instead of automatically rejecting low-scoring jobs, provide warnings and let the user decide.

### **3.4. PDF text extraction does not prove ATS compatibility**

**Severity: Medium**

`pypdf` confirms that text can be extracted from the PDF. It cannot guarantee that Workday, Greenhouse, Lever or other recruitment systems will interpret it correctly. PDF extraction itself has inherent limitations.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub



Your checker should verify:

- Text extraction completeness and reading order.
- Expected section headings.
- Preservation of contact information.
- No missing or corrupted characters.
- Page count and absence of unintended blank pages.
- No invisible keyword stuffing.

Call this feature **ATS Readiness Check**, not ATS certification.

### **3.5. URL ingestion will not always work**

**Severity: Medium**

Trafilatura is primarily designed for extracting main content from HTML pages. JavaScript-rendered pages require additional rendering, and some job boards restrict automated access.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://trafilatura.readthedocs.io\&sz=32)

Trafilatura 2.4.0 documentation+2



Support URLs, local text files, Markdown files and standard input. If extraction fails, request pasted job content rather than adding Playwright and scraping infrastructure to the weekend MVP.

### **3.6. Personal data security is missing**

**Severity: High**

A public portfolio repository should never accidentally contain your real career profile, contact information, API credentials or generated resumes.

Keep real profiles and outputs in ignored directories. Include fictional examples in the repository, load YAML safely, and avoid sending names, emails and phone numbers to the model when they are unnecessary.

Local-first processing does not automatically mean private processing if you use a cloud LLM.

## **4. Competition and differentiation**

The resume-tailoring space already contains several open-source alternatives.

| Project                                                                                      | Primary capability                              | Competitive overlap |
| -------------------------------------------------------------------------------------------- | ----------------------------------------------- | ------------------- |
| [Resume Matcher](https://github.com/srbhr/Resume-Matcher?utm_source=chatgpt.com)             | AI tailoring, PDF generation, application tools | Very high           |
| [Career Tailor](https://github.com/chriestensonb/career-tailor?utm_source=chatgpt.com)       | Local-first CLI using Pydantic AI               | Very high           |
| [Reactive Resume](https://github.com/reactive-resume/reactive-resume?utm_source=chatgpt.com) | Comprehensive resume builder                    | High                |
| [Resume Tailor](https://github.com/vikhyat/resume-tailor?utm_source=chatgpt.com)             | CLI-based AI resume customization               | Very high           |

These projects already implement parts of your proposed workflow. Career Tailor, in particular, shares much of your proposed architecture and philosophy.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://github.com\&sz=32)

GitHub+3



Simply building another resume tailoring CLI will not differentiate you significantly.

Your positioning should be:

> **fit-cv — An evidence-grounded resume compiler that tailors career information to job requirements with traceable claims, deterministic validation and reproducible AI evaluations.**

| Differentiator                        | Priority |
| ------------------------------------- | -------- |
| Evidence-linked resume claims         | P0       |
| Strict, non-generative tailoring mode | P0       |
| Deterministic verification            | P0       |
| Explainable job-fit analysis          | P0       |
| Human-readable change reports         | P0       |
| Reproducible AI evaluations           | P0       |
| Lightweight PDF compilation           | P0       |
| Model-provider independence           | P1       |
| Batch job processing                  | P1       |

## **5. Recommended architecture**

AI operation

Deterministic logic

Output

The LLM never receives authority to modify the original career profile. It can propose changes only to a derived resume, which must pass the verification gate before publication.

## **6. Revised data models**

Four models are not sufficient to cleanly represent the system.

| Model            | Responsibility                                     |
| ---------------- | -------------------------------------------------- |
| `CareerProfile`  | Complete authoritative career information          |
| `EvidenceFact`   | Individual verified-by-user career claims          |
| `JobSpec`        | Extracted job information                          |
| `JobRequirement` | Individual requirement, importance and source text |
| `FitScore`       | Weighted matching results                          |
| `TailoredClaim`  | Generated text with evidence references            |
| `TailoredCV`     | Complete tailored resume                           |
| `AuditResult`    | Validation results and flagged claims              |
| `RunReport`      | Tokens, cost, duration and execution status        |

Keep identity, education, certifications, languages, dates and employment details under the original profile's control.

Do not let the model regenerate fields that can simply be copied.

## **7. Improved folder structure**

```
fit-cv/
├── .github/
│   └── workflows/
│       └── ci.yml
├── pyproject.toml
├── uv.lock
├── README.md
├── LICENSE
├── .env.example
├── .gitignore
├── examples/
│   ├── profile.yaml
│   └── jobs/
├── data/                       # Git ignored
├── output/                     # Git ignored
├── src/
│   └── fit_cv/
│       ├── cli.py
│       ├── config.py
│       ├── models.py
│       ├── profile.py
│       ├── ingest.py
│       ├── matching.py
│       ├── llm.py
│       ├── pipeline.py
│       ├── verify.py
│       ├── render.py
│       ├── report.py
│       └── templates/
│           └── resume.typ
└── tests/
    ├── fixtures/
    ├── test_matching.py
    ├── test_facts.py
    ├── test_injection.py
    ├── test_render.py
    └── test_pipeline.py
```

Notable architectural decisions:

- `matching.py` owns deterministic scoring.
- `llm.py` owns all model interactions.
- `pipeline.py` orchestrates execution without agent autonomy.
- `verify.py` independently validates results.
- The Typst template is bundled inside the installable Python package.
- `report.py` records measurements without requiring external infrastructure.

## **8. Improved CLI experience**

I would expand the CLI from three to five commands.

```
# Create a career profile
fit-cv init

# Analyze a job without generating a resume
fit-cv score job.txt

# Generate a tailored resume
fit-cv apply job.txt

# Verify a previous generated result
fit-cv verify output/job-001/

# Benchmark the system
fit-cv eval
```

Additional options:

```
fit-cv apply job.txt --strict
fit-cv apply job.txt --dry-run
fit-cv apply job.txt --model <provider:model>
fit-cv apply job.txt --max-cost 0.05
fit-cv apply job.txt --output ./applications/
```

The terminal experience is particularly important because it replaces the entire frontend.

fit-cv — illustrative terminal output

$ fit-cv apply backend-engineer.txt

FIT-CV / EVIDENCE-GROUNDED RESUME COMPILER

Career profile loaded — 38 evidence facts

Job requirements extracted — 14 requirements

Candidate evidence matched

Tailored resume generated

Factual validation passed

PDF text extraction passed

Job fit

84/100

Missing skills: Kubernetes, Terraform

Evidence coverage

12/12 claims linked

PROPOSED CHANGES

\- Built 3 REST APIs using FastAPI and SQL.

\+ Developed 3 REST APIs with FastAPI and SQL.

Evidence: fact_001

Runtime

## **8.4s**

API cost

## **$0.003**

Rule violations

## **0**

✓ output/backend-engineer/resume.pdf

✓ output/backend-engineer/audit.json

✓ output/backend-engineer/fit-report.md

The runtime, cost and scores above are illustrative, not actual benchmark results.

## **9. Evaluation strategy**

This is where the project can become substantially more valuable for your portfolio.

Do not simply evaluate whether the model produces a good-looking resume. Measure whether the system behaves reliably under normal and adversarial conditions.

### **Evaluation dataset**

| Test scenario                   | Expected behavior                      |
| ------------------------------- | -------------------------------------- |
| High-match job                  | Select the most relevant experience    |
| Low-match job                   | Warn about significant skill gaps      |
| Missing mandatory qualification | Flag the blocker                       |
| Prompt injection                | Ignore unauthorized instructions       |
| Fabricated achievement          | Reject unsupported claim               |
| Modified numerical metric       | Reject unauthorized change             |
| Seniority inflation             | Reject unsupported seniority           |
| Nonexistent evidence reference  | Fail validation                        |
| Invalid model response          | Retry within limits or fail safely     |
| Provider unavailable            | Exit gracefully without invalid output |
| PDF overflow                    | Warn or fail the rendering check       |
| Corrupted text extraction       | Reject the generated PDF               |

### **Target metrics**

Unsupported claims in strict mode

0

Evidence reference coverage

100%

Invalid metric rejection on test set

100%

Injection resistance on test set

100%

PDF text completeness

100%

Target median runtime

< 15 sec

Target cost per resume

< $0.01

Typical model requests

1–2

Proposed acceptance targets, not measured performance or universal security guarantees.

Keep two types of tests separate:

| Deterministic tests      | Live AI evaluations             |
| ------------------------ | ------------------------------- |
| Run on every commit      | Run manually or before releases |
| Mock model responses     | Use actual models               |
| No API costs             | Controlled API budget           |
| Reproducible             | Potentially variable            |
| Validate system behavior | Measure model behavior          |

You do not need hundreds of tests. Around 12–20 focused regression tests and 5–10 live evaluation cases are sufficient for the initial project.

## **10. Revised 10-hour implementation roadmap**

Given the strict weekend constraint, I would prioritize a working end-to-end pipeline over implementing all the advanced features.

Hours 1–2

**Foundation**

Profile schemas, evidence IDs, CLI setup, fictional fixture.

Hours 3–4

**Intelligence**

Structured requirement extraction, matching and optional rewriting.

Hours 5–6

**Verification**

Evidence validation, strict mode, bounded retries and diff.

Hours 7–8

**Output**

Typst template, PDF checks, reports and CLI integration.

Hour 9

**Assurance**

Regression tests, injection tests and live evaluation.

Hour 10

**Portfolio release**

README, architecture diagram, terminal recording and benchmark report.

### **Scope boundaries**

| Build this weekend         | Defer                      |
| -------------------------- | -------------------------- |
| YAML career profile        | Existing CV import         |
| Job ingestion              | Automated job discovery    |
| Evidence-based matching    | Job application tracker    |
| One resume template        | Template marketplace       |
| Factual guardrails         | Cover letter generation    |
| CLI and PDF export         | Web dashboard              |
| Local evaluation reports   | Observability platform     |
| One configured AI provider | Extensive provider testing |

Ten hours is plausible for a functional prototype using agent-assisted development. A fully polished, cross-platform, release-ready package could take longer.

## **11. Portfolio positioning**

Considering your goal of demonstrating engineering skills to larger technology companies, this project should demonstrate more than the ability to integrate an AI API.

| Competency              | Demonstrated through                                |
| ----------------------- | --------------------------------------------------- |
| AI engineering          | Structured generation and model integration         |
| AI safety               | Prompt-injection resistance                         |
| LLM evaluation          | Adversarial dataset and benchmarks                  |
| Software architecture   | Separation of probabilistic and deterministic logic |
| Data engineering        | Structured evidence and provenance                  |
| Security engineering    | Data isolation and input validation                 |
| Developer experience    | Installable CLI and terminal UX                     |
| Quality assurance       | Automated tests and CI                              |
| Performance engineering | Token, latency and cost measurements                |

For your Helm workspace, this belongs under **Shipwright**, using the existing worker/reviewer workflow. Have the reviewer independently attempt to introduce unsupported resume claims and bypass the validation gate before approving the release.

## **12. Commercial potential**

I would not initially pursue this as a standalone paid SaaS.

| Direction                             | Rating |
| ------------------------------------- | ------ |
| Personal productivity tool            | 10/10  |
| Open-source project                   | 9.5/10 |
| AI engineering portfolio project      | 9.3/10 |
| Developer CLI product                 | 8.5/10 |
| Component of a larger career platform | 8.5/10 |
| Standalone paid SaaS                  | 5.5/10 |

There are already competing free and open-source solutions. The commercial opportunity would be stronger if the evidence-grounded engine eventually became a component of a broader job-search or recruitment product.

For now, the greatest return is personal utility, technical credibility and a publicly demonstrable engineering project.

## **13. Final ranking**

Original specification

# **8.2/10**

Strong concept

Revised specification

# **9.3/10**

Strong engineering project

Architecture

7.5

9.5

Reliability

6.5

9.0

Portfolio value

8.5

9.5

Differentiation

7.0

8.5

Technical stack

9.0

9.5

Scope management

9.5

9.5

Original

Revised

**Final decision: GO. Build from scratch.**

Keep the Python CLI, Pydantic AI and Typst stack. Do not fork a larger resume platform for a project of this size.

The ratings, scoring weights, implementation estimates and benchmark targets are my design judgments. No implementation has been built or tested as part of this review.

Above all, follow this engineering principle:

**Use AI to understand and propose. Use deterministic code to enforce and verify. Use evidence to justify every claim.**

That is what makes `fit-cv` an AI engineering project rather than another AI wrapper.
