---
name: bib-and-data-sync
description: >-
  Dispatches the bib-and-data-sync subagent to run score_tex.py, cross-check
  all LaTeX citation keys against .bib files (and connected Zotero/literature
  tools), inspect .log/.blg build warnings, verify table values against local
  CSV/JSON result files, and generate clean Main vs. Supplementary booktabs
  tables. Invoke via /bib-and-data-sync.
---

# Bib & Data Sync (`/bib-and-data-sync`)

Synchronize citations, LaTeX build logs, and quantitative `booktabs` tables
against local `.bib` and result files.

## Procedure
1. **Locate project assets:** Read the active repo's `AGENTS.md` (if present)
   to find `.bib` file(s), local results/data directories, build logs
   (`*.log`, `*.blg`), and Supplementary/Appendix table destinations.
2. **Dispatch the `bib-and-data-sync` subagent** (Antigravity:
   `invoke_subagent` with `TypeName: "bib-and-data-sync"`,
   `Role: "Bibliography & Data Verifier"`; Claude Code: spawn the
   `bib-and-data-sync` subagent; Codex/Cursor: follow
   `agents/bib-and-data-sync.md` directly), passing:
   * Target `.tex` file(s) (or full manuscript scope for unused-key checks),
   * Absolute path to [score_tex.py](./scripts/score_tex.py),
   * Paths to `AGENTS.md`, `*.bib`, build logs, and any CSV/JSON result files,
   * Whether to generate read-only audit/diffs (default) or apply table/bib
     updates directly.
3. **Leverage global tools when needed:** Because `bib-and-data-sync` sets
   `inheritMcp: true`, it can query connected global Zotero MCP servers or
   literature databases to resolve missing DOIs/metadata without ever inventing
   entries. For deep full-text claim auditing of cited papers, pair with the
   globally installed `citation-checker` skill.
4. **Return the verified scorecard**, missing/unused BibTeX report, `.log`/`.blg`
   check, exact numeric precision table, and clean `[MAIN TABLE]` /
   `[SI/APPENDIX TABLE]` `booktabs` LaTeX output.
