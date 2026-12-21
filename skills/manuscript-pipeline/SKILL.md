---
name: manuscript-pipeline
description: >-
  Orchestrates the full closed-loop multi-agent scientific manuscript workflow:
  storyboard contract -> grounded drafting -> parallel read-only auditing
  (rigor-auditor + narrative-editor + bib-and-data-sync) -> rubric convergence
  gate -> voice-calibrated de-ai-editor -> final anti-regression check. Invoke
  via /manuscript-pipeline for end-to-end drafting or full-section revision.
---

# Manuscript Pipeline (`/manuscript-pipeline`)

End-to-end closed-loop multi-agent workflow enforcing Tier-1 deterministic
verification, Tier-2 weighted rubric scoring, and Tier-3 anti-oscillation
convergence. Read [rubric.md](../../references/rubric.md) before starting.

## Pipeline Modes
* **Draft Mode** (from notes/data): Starts at Stage 0 (Storyboard) -> Stage 1
  (Draft) -> Stages 2–5.
* **Revision / Audit Mode** (existing `.tex` section): Starts directly at
  Stage 2 (Parallel Audit) -> Stages 3–5.

---

## Stage 0: Storyboard Gate (Draft Mode Only)
1. Read the active repo's `AGENTS.md`, source notes, and data files.
2. Build or confirm a plain-text `storyline.md` contract using
   [storyline.template.md](../../templates/storyline.template.md) locking the
   backbone spine, novelty contrast, and Main-vs-SI triage.
3. If the user has not yet approved the narrative spine, pause briefly for
   approval before drafting prose.

## Stage 1: Grounded Drafting (Draft Mode Only)
Dispatch the `science-drafter` subagent (Antigravity `invoke_subagent`, Claude
Code subagent, or `agents/science-drafter.md` protocol) to convert the approved
storyline and notes into grounded Main-text LaTeX + a Suggested Supplementary /
Appendix Box. Never invent citations or numbers.

## Stage 2: Parallel Multi-Perspective Audit (Read-Only)
1. First run Tier-1 [score_tex.py](../bib-and-data-sync/scripts/score_tex.py)
   on the target `.tex` file(s) with `--bib` (and `--log`/`--blg` /
   `--fingerprint` when available).
2. In a **single parallel turn** (or sequentially in single-agent runtimes),
   dispatch up to three isolated subagents (sending the Tier-1 scorecard and
   [rubric.md](../../references/rubric.md) to each):
   * `rigor-auditor` *(read-only Technical Skeptic)* -> scores `D1`, `D3`,
     technical `D4`; flags `P0/P1/P2` grounding/overclaim/control issues.
   * `narrative-editor` *(read-only Senior Editor)* -> scores `D2`, structural
     `D4`, `D5`; checks backbone spine, novelty clarity, and Main-vs-SI triage.
   * `bib-and-data-sync` *(Bibliography & Data Verifier)* -> verifies `.bib`
     keys, build logs, and CSV/JSON table precision (only needed if data tables
     or citations changed beyond what `score_tex.py` already verified).

## Stage 3: Synthesis & Rubric Convergence Gate
Combine all subagent reports into one unified scorecard:
* Combine `D4 = avg(rigor D4, narrative D4)`.
* Compute `Weighted Total = 0.25*D1 + 0.25*D2 + 0.20*D3 + 0.15*D4 + 0.15*D5`.
* Resolve any conflict between reviewers strictly by **severity precedence**:
  `P0 Grounding/Validity > P1 Backbone/Triage/Novelty > P2 Style/Cadence`.
* **Check escalation condition:** If any `P0` blocker requires missing
  experimental data, missing controls, or unverified references not in the
  workspace, **STOP and escalate** those exact `\todo{[VERIFY: ...]}` items
  to the author.
* **Structural/Rigor Revision (if needed):** If any `P0` fixable issue exists,
  `D2 < 3`, or `Weighted Total < 4.20`, apply targeted fixes (moving triaged
  clutter to the SI box and tightening rigor) via `science-drafter`.

## Stage 4: Voice-Calibrated De-AI Polish
Once structural/rigor blockers are resolved (and `D1 >= 4`, `D2 >= 3`,
`D3 >= 4`), dispatch `de-ai-editor` *(Scientific De-AI Copyeditor)* to remove
AI clichés, hedge stacking, and table-narration prose without touching LaTeX
macros, caveats, or novelty contrasts.

## Stage 5: Final Anti-Regression Gate (Hard Cap: Max 2 Cycles)
1. Re-run `score_tex.py` (including `--diff-check` against the pre-edit text if
   edited on disk) to prove **0 P0 blockers**, **0 dropped macros/citations**,
   and **0 banned clichés**.
2. Briefly verify that `de-ai-editor` did not delete any boundary condition,
   uncertainty bound, or novelty contrast from Stage 2–3.
3. **Pass Criteria:** 0 Tier-1 blockers, 0 Tier-2 vetoes, weighted score
   **>= 4.20 / 5.00**, and no single dimension `< 3`.
4. **Hard Cap:** Never run more than **2** full revision cycles. If any
   issue remains after Cycle 2, report the final scorecard and hand remaining
   author decisions back cleanly.

*(Tip: After compiling the updated PDF, users can inspect margin comments and
bounding-box highlights using the globally installed `Deep Review` plugin.)*
