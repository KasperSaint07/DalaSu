# AI Use Log Addendum — MTR Audit & Revision (v3)

This addendum records generative AI assistance across the MTR review and revision chain up to **26 Dec 2026**. It does **not** alter `docs/ai-log.md` (which covers PA1 only). Key prompts are recorded separately in [`MTR_Key_Prompts.md`](MTR_Key_Prompts.md). **Human verification and team sign-off of the v3 package have not yet been completed.**

## Chain of AI Tool Contributions

| Tool | Stage / Task | Artifacts Touched | Verification Performed |
| :--- | :--- | :--- | :--- |
| **Codex** *(reported by user prompt)* | Initial audit of two submitted MTR documents; drafting the v1 revision prompt; reviewing v1 outputs and drafting v2 prompt; reviewing v2 outputs and drafting targeted v3 prompt | Review prompts and audit criteria provided to this workflow (original external transcripts not included in repo) | Flagged gaps across rounds: YouTrack completion dates & missing `2026-W47`, Flutter cache permissions vs. missing CLI, fresh `pytest` log, component test row accuracy, PA2 milestone table, two wording fixes (offline ML inference latency & `require_found`), A/B/C/D requirement categories, Git untracked vs. published state, HTML escaping in Markdown (`ET₀`/`ETc`), and DOCX portrait layout |
| **Gemini** *(current executor)* | Primary-source verification against local repository, evidence log capture, chart generation, compiling v1, v2, and v3 report packages | `output/mtr-review/` (v1), `output/mtr-review-v2/` (v2), and `output/mtr-final/` (`DalaSu_MTR_Progress_Report.docx`, `MTR_Remaining_Gaps_RU_v3.md`, `MTR_AI_Log_Addendum_v3.md`, `MTR_Key_Prompts.md`, `MTR_Changes_RU_v3.md`, `README.md`, `evidence/*`) | Ran `git status`/`ls-files`/`ls-tree`/`log`/`shortlog`, `pytest` (saved to `evidence/pytest-mtr-audit-2026-12-26.txt`), `/opt/homebrew/bin/flutter --version` (cache block saved), stdlib XML parse of `youtrack-DAL-export.xlsx` (including continuous 10 ISO weeks `W42`–`W51` with `W47`), read `data/README.md`, `preferences.dart`, `routes.py`, `app_router.dart`, `ownership.py`, `recommendations/schemas.py`, `docs/05`, `06`, `17`, `comparison_metrics.csv`; generated v3 charts; converted DOCX via `docx_from_md.py` + LibreOffice + `pypdfium2` and visually inspected all 14 continuous portrait pages |

## Input Documents Actually Read in This Workflow

- `MTR Midterm Review Prototype Demonstration.docx` (official MTR requirements)
- `DalaSu_MTR_Progress_Report.docx` (initial draft generated in this conversation)
- `PA1_DalaSu_Report.docx` and `DalaSu_PA2.docx` (external local uploads; confirmed **not** present in local Git tag trees `pa1`/`pa2`)
- Repository files at `c1eb87e732ac67fa1052626aff3a81c8246779ff` (`main`, tag `pa2`): `data/README.md`, `docs/05-technology-comparison.md`, `docs/06-requirements.md`, `docs/10-project-management-and-risks.md`, `docs/11-supervisor-feedback.md`, `docs/17-api-contract.md`, `docs/ai-log.md`, `docs/adr/`, `requirements-backend.txt`, `reports/comparison_metrics.csv`, `src/ml/evaluation/compare_models.py`, `src/backend/routes/routes.py`, `src/backend/routes/health.py`, `src/backend/routes/crops.py`, `src/backend/services/ownership.py`, `src/backend/modules/recommendations/schemas.py`, `src/frontend/lib/app/router/app_router.dart`, `src/frontend/lib/features/settings/presentation/preferences.dart`, `deliverables/pa2-evidence/README.md`, `evidence/pytest-pa2-historical.txt`, `deliverables/pa2-evidence/youtrack-historical-from-docs.csv`, `deliverables/pa2-evidence/youtrack-DAL-export.xlsx` (parsed via XML).

## Ready-to-Append Snippet for `docs/ai-log.md` (Do Not Apply Automatically)

> **MTR Progress Report Audit & Revision (Dec 2026):** Codex audited the initial MTR draft, v1, and v2 revisions, flagging factual, methodological, and layout gaps. Gemini verified repository files, saved local check logs (`pytest`, Flutter CLI cache status, continuous 10-week YouTrack ISO throughput including inactive `2026-W47`), generated revised charts, and compiled `DalaSu_MTR_Progress_Report.docx` with companion gap, prompt, and change logs under `output/mtr-final/`. Key prompts are tracked in `MTR_Key_Prompts.md`. Pending human verification and sign-off by both team members before tagging `mtr`. No AI tools will be used during the live MTR oral Q&A.

## Final package editing — Codex

Codex prepared the final package from v3, corrected remaining wording and document flow, copied the historical PA2 test log without modification, and added a demonstration/submission checklist. No source code or tags were changed and tests were not rerun. Team verification remains pending.
