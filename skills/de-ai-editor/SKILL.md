---
name: de-ai-editor
description: >-
  Dispatches the de-ai-editor subagent to strip LLM clichés, hedge stacking,
  participial tails, and table-narration prose while matching the author's
  voice fingerprint, followed by a deterministic macro-preservation diff check.
  Invoke via /de-ai-editor when polishing LaTeX drafts.
---

# De-AI Editor (`/de-ai-editor`)

Clean synthetic AI phrasing and restore natural, punchy scientific voice while
mechanically verifying that zero LaTeX macros, citations, caveats, or novelty
contrasts were dropped.

## Procedure
1. **Run Tier-1 pre-scan:** Execute
   [score_tex.py](../bib-and-data-sync/scripts/score_tex.py) on the target
   `.tex` file(s) (pass `--fingerprint <approved.tex>` if the repo's
   `AGENTS.md` specifies a voice exemplar or reference chapter) to list exact
   banned clichés, hedge stacks, participial tails, and cadence deltas.
2. **Dispatch the `de-ai-editor` subagent** (Antigravity: `invoke_subagent`
   with `TypeName: "de-ai-editor"`, `Role: "Scientific De-AI Copyeditor"`;
   Claude Code: spawn the `de-ai-editor` subagent; Codex/Cursor: follow
   `agents/de-ai-editor.md` directly), passing:
   * Target `.tex` path(s), `AGENTS.md`, voice exemplar / fingerprint output,
     and the exact Tier-1 cliché & cadence report.
   * Explicit instruction on whether to return surgical diffs only (default
     unless the user asked for direct in-place edits).
   * Strict invariant: **never drop `\cite*`, `\ref`/`\label`/`\Cref`, `\qty`,
     `\unit`, `\ce`, uncertainty bounds, boundary conditions, or novelty
     contrasts.**
3. **Run anti-regression check (mandatory after in-place edits):** If edits
   were written to disk, run `score_tex.py --diff-check <before> <after>` (or
   compare git diff + re-run `score_tex.py`) to confirm 0 dropped macros,
   0 remaining banned clichés, and improved cadence.
4. **Present the surgical diff**, the bullet log of removed clichés, and the
   before/after Tier-1 scorecard summary.
