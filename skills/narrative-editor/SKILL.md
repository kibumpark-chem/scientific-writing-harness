---
name: narrative-editor
description: >-
  Dispatches the strictly read-only narrative-editor subagent (Senior Journal
  Editor lens) to evaluate backbone story clarity, scientific novelty framing,
  Main-vs-Supplementary evidence triage, figure-to-text alignment, and
  Given-to-New flow. Invoke via /narrative-editor to make main text clearer and
  more compelling without losing rigor.
---

# Narrative Editor (`/narrative-editor`)

Run a read-only Senior Editor critique focused on narrative spine, Main-vs-SI
triage (anti-number-dumping), and scientific novelty clarity.

## Procedure
1. **Locate targets & context:** Identify the target `.tex` file(s), section
   type (*Abstract, Introduction, Methods, Results, Discussion*), the repo's
   `AGENTS.md` (especially its Supplementary/Appendix destination), and any
   `storyline.md` contract if present.
2. **Optional Tier-1 clutter pre-scan:** If not already run this turn, run
   [score_tex.py](../bib-and-data-sync/scripts/score_tex.py) on the target
   `.tex` file(s) so `narrative-editor` receives exact number-density clutter
   and sentence-cadence stats.
3. **Dispatch the read-only `narrative-editor` subagent** (Antigravity:
   `invoke_subagent` with `TypeName: "narrative-editor"`, `Role: "Read-Only
   Senior Editor"`; Claude Code: spawn the read-only `narrative-editor`
   subagent; Codex/Cursor: follow `agents/narrative-editor.md` strictly in
   read-only mode), passing:
   * Target `.tex` path(s), section type, `AGENTS.md`, `storyline.md` (if any),
     and [rubric.md](../../references/rubric.md).
   * Tier-1 cadence & number-density summary (if run).
   * Reminder: **read-only critique only; never modify `.tex` files.**
4. **Present the editorial report** including:
   * One-Sentence Novelty & Backbone Verdict,
   * Tier-2 scores (`D2`, structural `D4`, `D5`),
   * Paragraph-by-paragraph Topic-Sentence Spine Check,
   * Prioritized `P0 / P1 / P2` Main-vs-SI triage actions (`[KEEP IN MAIN]`,
     `[MOVE TO SI/APPENDIX]`, `[FIGURE/TABLE ONLY]`).
