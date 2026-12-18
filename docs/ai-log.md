# AI Use Log — DalaSu (PA1)

This log documents the generative AI tools used during the development of **DalaSu** and preparation of **PA1: Problem Definition and Related Work**. All outputs were reviewed, verified, and accepted by the project team (Aldiyar Amangeldi and Madiyar Amanzhol).

## Tools Used

| Tool | Role in Project | Sections / Artifacts Supported | Verification Method |
| :--- | :--- | :--- | :--- |
| **Claude** | Code review, refactoring, documentation clarity | Backend modules, repository documentation (`docs/`), narrative structure | Manual review, `pytest`, Alembic migration checks, supervisor review |
| **Codex** | Implementation and test scaffolding | ML evaluation scripts, automated tests, FastAPI boilerplate | Executed locally in project `.venv`; metrics checked against `reports/comparison_metrics.csv` |
| **Gemini** | PA1 rubric mapping, citation verification, survey charts, DOCX report formatting | `PA1_DalaSu_Report.docx`, comparative tables, survey visualizations, this `ai-log.md` | Checked every DOI/URL, survey screenshot count, and repo metric; personal contact data stripped |

## Key Prompts (PA1 Preparation)

1. **Rubric Analysis (Gemini, 2026-12-17):**
   - *Prompt:* Analyze `PA1 Problem Definition and Related Work.docx` and explain all submission requirements, grading rubric weights, and rules.
   - *Outcome:* Structured checklist covering Moodle deliverables, Git tag `pa1`, IEEE style, AI Use Statement, and 30-point grading breakdown.
2. **Action Plan & Data Gathering (Gemini, 2026-12-17):**
   - *Prompt:* Build an execution plan accounting for an already-developed repository where mainly theoretical packaging and problem justification remain.
   - *Outcome:* Prioritized workflow aligned to the 50% literature/systems comparison rubric weight.
3. **Repository, Survey & Report Assembly (Gemini, 2026-12-17):**
   - *Prompt:* Inspect the connected `DalaSu` repository (`README.md`, `docs/`, `reports/`), analyze the anonymised Google Form survey screenshots (n = 8), verify the IEEE bibliography, and produce the complete English PA1 Word report (`.docx`).
   - *Outcome:* Generated `PA1_DalaSu_Report.docx` with charts, landscape comparison table, technology trade-offs, MoSCoW scope/MVP, verified US-Ne2 metrics, and IEEE references. Caught two factual updates: (a) AmeriFlux FLUXNET-1F US-Ne2 OSTI publication year is 2025 (not 2026), and (b) 2 of 8 survey respondents (25%) selected readiness to review a prototype (synced in `docs/02-evidence-of-relevance.md`).

## Privacy & Integrity Statement

- No personal data (phone numbers, email addresses, or private respondent names from Google Forms) and no API keys/secrets are included in this log or in the repository.
- Before applying the final `pa1` Git tag, add any additional key Claude/Codex prompts from your local development sessions below if applicable.
