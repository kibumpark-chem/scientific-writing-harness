---
name: rigor-auditor
description: >-
  Runs Tier-1 deterministic verification (score_tex.py) and dispatches the
  strictly read-only rigor-auditor subagent (Reviewer 2) to audit LaTeX
  sections for unverified claims, overclaiming, missing controls, notation
  drift, decorative citation clusters, and tense errors. Invoke via
  /rigor-auditor when checking scientific rigor without editing .tex files.
---

# Rigor Auditor (`/rigor-auditor`)

Run a zero-bias, read-only technical audit combining Tier-1 deterministic
checks with the isolated `rigor-auditor` subagent.

## Procedure
1. **Identify targets & context:** Locate the target `.tex` file(s), the repo's
   `AGENTS.md`, project `.bib` file(s), any referenced local data/result files,
   and build logs (`*.log`, `*.blg`) if present.
2. **Run Tier-1 deterministic check first:** Execute
   [score_tex.py](../bib-and-data-sync/scripts/score_tex.py) on the target
   `.tex` file(s) with `--bib` (and `--log`/`--blg` if available) to capture
   exact counts of missing citations, unresolved refs, `\todo` markers, banned
   clichés, decorative citation clusters, and number-density warnings.
3. **Dispatch the read-only `rigor-auditor` subagent** (Antigravity:
   `invoke_subagent` with `TypeName: "rigor-auditor"`, `Role: "Read-Only
   Technical Skeptic"`; Claude Code: spawn the read-only `rigor-auditor`
   subagent; Codex/Cursor: follow `agents/rigor-auditor.md` strictly in
   read-only mode), passing:
   * Target `.tex` path(s) and section type (*Abstract, Introduction, Methods,
     Results, Discussion*).
   * Paths to `AGENTS.md`, `*.bib`, referenced result files, and
     [rubric.md](../../references/rubric.md).
   * The exact Tier-1 `score_tex.py` output.
   * Reminder: **do not modify any `.tex` or `.bib` files.**
4. **Optional full-text claim check:** If `rigor-auditor` flags suspicious
   citation attributions that require reading the cited papers' full text,
   suggest running the globally installed `citation-checker` skill on those
   specific claims.
5. **Present the diagnostic report** with Tier-1 metrics, Tier-2 scores
   (`D1`, `D3`, technical `D4`), prioritized `P0 / P1 / P2` findings with
   `[KEEP IN MAIN]` vs. `[ADD TO SI/APPENDIX]` tags, and any human escalation
   `\todo{[VERIFY: ...]}` items.
