---
name: science-drafter
description: >-
  Dispatches the isolated science-drafter subagent to convert rough notes,
  bullet points, or an approved storyline.md contract into concise,
  evidence-grounded LaTeX paragraphs plus a separate Supplementary/Appendix
  triage box without inventing citations or metrics. Invoke via
  /science-drafter or when drafting LaTeX scientific prose.
---

# Science Drafter (`/science-drafter`)

Draft concise, grounded, narrative-first LaTeX prose using the dedicated
`science-drafter` subagent.

## Procedure
1. **Gather inputs:** Identify the target `.tex` section (or destination),
   source notes / `storyline.md`, the repo's `AGENTS.md` (if present), any
   author voice exemplar, relevant `.bib` file(s), and any local result files.
2. **Check if a storyline exists:** If drafting a multi-paragraph section from
   unstructured notes with no outline yet, either run `/story-architect` first
   or instruct `science-drafter` to lead with a 4-line Backbone Spine and
   Main-vs-SI Triage Plan.
3. **Dispatch the isolated `science-drafter` subagent** (Antigravity:
   `invoke_subagent` with `TypeName: "science-drafter"`, `Role: "Scientific
   Manuscript Drafter"`; Claude Code: spawn the `science-drafter` subagent;
   Codex/Cursor: execute the `agents/science-drafter.md` protocol directly),
   passing:
   * Exact paths to `AGENTS.md`, source notes / `storyline.md`, `.bib`, data
     files, and voice exemplar (if present).
   * Target section type (*Abstract, Introduction, Methods, Results,
     Discussion*).
   * Whether the subagent should return a surgical diff/snippet only (default)
     or apply edits directly to a specified `.tex` file.
4. **Verify output before returning:** Confirm that zero unverified numbers or
   citation keys were invented, any missing items use `\todo{[VERIFY: ...]}`,
   and minor controls/ablations were cleanly separated into the Suggested
   Supplementary / Appendix Box rather than dumped into main prose.
