# Key Prompts Log — MTR Audit & Revision Chain

This file records the key prompts used across the MTR Progress Report audit and revision workflow up to **26 Dec 2026**, supporting the MTR AI-disclosure requirement (`docs/ai-log.md` + key prompts). Hidden model reasoning, credentials, and personal data are excluded.

**Source note:** External Codex prompts/reviews executed outside this chat are summarized where the exact original prompt text is not available verbatim in the repository or conversation archive.

## 1. Initial MTR Audit Prompt (Codex → Gemini) — *Summary (exact full text truncated in archive)*

- **Source:** User-provided audit prompt after reviewing the initial 10-page `DalaSu_MTR_Progress_Report.docx` against `MTR Midterm Review Prototype Demonstration.docx` and repository `/Users/amangeldi/Desktop/Diploma/DalaSu/DalaSu`.
- **Core instruction:** Act as technical editor and auditor for DalaSu. Revise the English Word report and create a separate Russian gap list. Verify every material claim against code, tests, Git history, and primary sources. Distinguish *Implemented and verified*, *Implemented but not verified*, *Planned*, and *Deferred*. Never fabricate test results, hours, EV/AC, screenshots, PR reviews, or approvals; do not modify source code, migrations, dependencies, or Git tags; do not guarantee 40/40.

## 2. v1 Re-audit & Revision Prompt (Codex → Gemini) — *Summary (exact full text truncated in archive)*

- **Source:** User-provided re-audit prompt targeting `output/mtr-review/DalaSu_MTR_Progress_Report_Revised.docx`, `MTR_Remaining_Gaps_RU.md`, and `MTR_AI_Log_Addendum.md`.
- **Core instruction:** Cross-check claims against actual evidence (`docs/06`, `10`, `17`, `ai-log.md`, `adr/`, `data/README.md`, `reports/comparison_metrics.csv`, `deliverables/pa2-evidence/youtrack-DAL-export.xlsx`, `pytest-full.txt`, Git history). Distinguish current verification runs from historical logs; do not treat contracts, ORM models, mocks, or unit tests as working E2E scenarios; do not modify existing AI logs or source code.

## 3. v2 → v3 Targeted Polish Prompt (User / Codex review → Gemini) — *Summary (exact full text truncated in archive)*

- **Source:** User-provided v3 targeted fix prompt targeting `/Users/amangeldi/Downloads/DalaSu_MTR_Progress_Report_Revised_v2.docx`, `mtr_changes_ru.md`, `mtr_ai_log_addendum_v2.md`, and `mtr_remaining_gaps_ru_v2.md`.
- **Core instructions (10 targeted items):**
  1. Do not rewrite from scratch; preserve verified facts and strong v2 fixes.
  2. Fix DOCX layout to continuous portrait with zero awkward portrait↔landscape breaks; render and inspect all pages.
  3. Fix the component testing table row (`Fields / Soil / Plantings / Weather / Advice / Journal`) to accurately report unit schema/metadata/import tests, skipped migration test, and unimplemented E2E.
  4. Add missing inactive week `2026-W47` (`0 created, 0 completed, 3 open`) to the YouTrack table, chart, and evidence files; distinguish 9 active vs. 10 continuous ISO weeks.
  5. Add a compact PA2 milestone/schedule comparison table marking unconfirmed shifts as proposals.
  6. Apply two exact technical wording fixes (offline ML inference/latency and `require_found` owner-filtering responsibility).
  7. Refine A/B/C/D requirement categories and split tag/access/Moodle status into 5 separate rows using *"не подтверждено"* where unchecked.
  8. Explicitly distinguish working-directory untracked files (`output/`, `deliverables/`) vs. Git-tracked vs. tag trees vs. remotely published state.
  9. Create `MTR_Key_Prompts.md` and link it from `MTR_AI_Log_Addendum_v3.md`.
  10. Replace HTML subscript escapes (`ET&lt;sub&gt;0&lt;/sub&gt;` / `ET&lt;sub&gt;c&lt;/sub&gt;`) with clean Unicode `ET₀` / `ETc` across all `.md` files and run a final cross-file consistency check.

## 4. Summary of Verification Instructions (Shared Across Audits)

> "Do not claim report edits complete project implementation or guarantee 40/40. Do not modify source code, dependencies, migrations, SDK settings, permissions, Git tags, or remote resources. Do not commit or publish materials. Save outputs in a dedicated package folder without overwriting input files."
