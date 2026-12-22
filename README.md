# Scientific Writing Harness (Cross-Agent Scientific Manuscript Plugin)

A portable, repo-agnostic **multi-agent scientific manuscript harness** built as a native **Google Antigravity** plugin with first-class compatibility layers for **Claude Code**, **OpenAI Codex**, **Cursor**, and **standalone Python CI**. Designed for high-impact journal papers and PhD dissertations where **narrative clarity**, **Main-vs-Supplementary evidence triage**, **preserved scientific novelty**, and **zero-fabrication rigor** must coexist.

---

## Why This Harness Exists

Most LLM writing workflows fail in one of two opposite ways:
* **Unchecked drafting** fabricates citations, pads prose with AI clichés, and makes causal overclaims.
* **Naive "rigor" prompts** panic and dump every number, p-value, and routine control into main text, burying the conceptual story and scientific innovation.

This plugin enforces **high-impact editorial discipline** through **tool-isolated subagents** and a **3-tier scoring system**:

1. **Figure-First Backbone Story (The Figure-Walk Test & No Number Dumping):** A reader should be able to reconstruct the entire main story (*Question -> Mechanism/Insight -> Decisive Evidence -> Why It Matters*) **just by walking through the Main figure panels and bold takeaway titles in sequence**. Main text carries only 1–2 load-bearing quantities per claim; secondary ablations, sensitivity sweeps, and routine control panels are routed to Supplementary Information / Appendices with concise main-text pointers.
2. **Preserve Scientific Novelty Without Hype:** Explicitly contrast what prior work assumed or could not resolve against the advance here—banning empty hype words (*groundbreaking, revolutionary, cutting-edge*) without letting editing flatten genuine innovation into timid prose.
3. **True Multi-Agent Tool Isolation:** Critics (`rigor-auditor`, `narrative-editor`) run in isolated **read-only** subagent contexts (`edit_file`, `write_file`, and `run_command` are mechanically withheld), eliminating drafting bias and preventing silent edits during review.
4. **3-Tier Quality & Convergence Gate:**
   * **Tier 1 (Deterministic Python, zero dependencies):** `score_tex.py` audits `\cite*`, `\ref`/`\Cref`/`\label`, `\todo`, banned clichés, hedge stacking, participial tails, decorative citation clusters, bio-ID-aware number-density clutter, **Figure-Walk integrity** (bold caption titles, panel counts, uncited/out-of-order figures), `--fingerprint` author cadence baselines, `.log`/`.blg` build warnings, and `--diff-check` macro preservation.
   * **Tier 2 (Weighted 5-Dimension Rubric):** Behaviorally anchored 0–5 rubric (`references/rubric.md`) with hard vetoes on factual grounding and causal overclaims, plus section-aware profiles (*Abstract, Introduction, Methods, Results, Discussion*).
   * **Tier 3 (Closed-Loop Convergence):**
     ```text
     Storyboard (storyline.md)
       -> Grounded Draft (Main + SI Triage Box)
       -> Parallel Read-Only Audit (rigor-auditor + narrative-editor + bib-and-data-sync)
       -> Rubric Gate (Weighted >= 4.2/5, 0 Vetoes, no Dim < 3)
       -> Voice-Calibrated De-AI Polish
       -> Deterministic Macro Anti-Regression Check (Max 2 Cycles)
     ```
5. **Global MCP Separation:** Personal research tools (Zotero MCP, `scientific-literature`, `Deep Review`) live in your global Antigravity config rather than inside this plugin—keeping this repo free of secrets, API keys, and machine-specific paths. Subagents with `inheritMcp: true` automatically inherit whatever MCP servers you have connected.

---

## Platform Compatibility & Quickstart

| Platform | Support | Install Command |
| :--- | :--- | :--- |
| **Google Antigravity** (App, CLI, VS Code Extension, Remote-SSH) | Native plugin (root `plugin.json`) | `git clone https://github.com/kibumpark-chem/scientific-writing-harness.git ~/.gemini/config/plugins/scientific-writing` |
| **Claude Code** | Full (5 tool-isolated subagents + 8 skills + `.claude/rules/`) | `python install.py --target claude-code` *(add `--project <repo>` for local install)* |
| **OpenAI Codex** | Full (8 skills + `AGENTS.md` guardrails + agent protocols) | `python install.py --target codex` *(add `--project <repo>` for local install)* |
| **Cursor** | Full (`.cursor/rules/*.mdc` + `.agents/skills/`) | `python install.py --target cursor --project <repo>` |
| **Standalone CLI / CI** | Full (`score_tex.py` stdlib-only Python 3.8+) | `python skills/bib-and-data-sync/scripts/score_tex.py draft.tex --bib refs.bib` |

*(Pass `--dry-run` to `install.py` to preview files before writing. See [adapters/README.md](adapters/README.md) for manual copy instructions and maintainer sync steps.)*

### Option 1: Google Antigravity (Local Machine, VS Code Extension, or Remote HPC Cluster)
Clone directly into Antigravity's global plugins directory (works on Linux, macOS, Windows, and **VS Code Remote-SSH** HPC clusters):

```bash
git clone https://github.com/kibumpark-chem/scientific-writing-harness.git ~/.gemini/config/plugins/scientific-writing
```
*(Or via the Antigravity CLI: `agy plugin install https://github.com/kibumpark-chem/scientific-writing-harness`.)*

Reload your VS Code / Antigravity window and all 8 slash commands are immediately available in **every** repository. Update anytime with:
```bash
git -C ~/.gemini/config/plugins/scientific-writing pull
```

### Option 2: Claude Code, OpenAI Codex, or Cursor
Clone the repo anywhere, then run the zero-dependency installer:
```bash
git clone https://github.com/kibumpark-chem/scientific-writing-harness.git
cd scientific-writing-harness

# Claude Code (global ~/.claude/, or pass --project /path/to/paper)
python install.py --target claude-code

# OpenAI Codex (global ~/.codex/, or pass --project /path/to/paper)
python install.py --target codex

# Cursor (project-scoped .cursor/rules/*.mdc + .agents/skills/)
python install.py --target cursor --project /path/to/paper
```

### Option 3: Antigravity Workspace-Scoped Install (Per-Repository)
Place `scientific-writing/` inside `<repo>/.agents/plugins/scientific-writing/`, or register its parent directory in `<repo>/.agents/plugins.json`:
```json
{
  "entries": [
    { "path": "agent-plugins" }
  ]
}
```

### Per-Project Setup (~1 Minute)
Copy [templates/AGENTS.project.template.md](templates/AGENTS.project.template.md) to the root of your manuscript repository as `AGENTS.md` and specify your `.bib` file, citation command (`\cite` / `\autocite` / `\citep`), Supplementary/Appendix target, protected macros, and data path.

> **HPC / Cluster Tip:** Keep your `AGENTS.md` identical between laptop and cluster by using a `.gitignored` relative symlink on the cluster (`ln -s /path/to/scratch/results ./results`) and pointing `AGENTS.md` to `./results/`.

---

## Slash Commands & Subagents

| Slash Command | Subagent(s) | Purpose | Modifies `.tex`? |
| :--- | :--- | :--- | :---: |
| `/story-architect` | *(coordinator)* | Build a plain-text `storyline.md` **Figure-Panel Backbone Map** + paragraph contract before drafting | No (writes `storyline.md`) |
| `/abstract-architect` | `narrative-editor`, `rigor-auditor`, `science-drafter` | Draft or audit high-altitude **5-beat abstracts** (1–3 key numbers max, zero number-dumping or jargon bloat) | Only if asked |
| `/science-drafter` | `science-drafter` | Draft grounded LaTeX main text + separate Suggested SI/Appendix box | Only if asked |
| `/rigor-auditor` | `rigor-auditor` *(read-only)* | Run Tier-1 `score_tex.py` + Reviewer 2 audit (grounding, controls, caption stats, overclaims, notation, tense) | **Never** |
| `/narrative-editor` | `narrative-editor` *(read-only)* | Senior Editor audit (**Figure-Walk Test**, backbone spine, novelty contrast, Main-vs-SI text & panel triage) | **Never** |
| `/de-ai-editor` | `de-ai-editor` | Remove LLM clichés, hedge stacks & table-narration prose + `--diff-check` macro guard | Only if asked |
| `/bib-and-data-sync` | `bib-and-data-sync` | Audit `\cite*`, `.log`/`.blg`, CSV/JSON numeric precision; build Main vs. SI `booktabs` tables | Only if asked |
| `/manuscript-pipeline` | *All 5 subagents* | End-to-end closed-loop pipeline with rubric convergence gate (max 2 cycles) | Controlled |

---

## Try the Deterministic Scorer (`score_tex.py`)

`score_tex.py` requires **Python 3.8+ standard library only** (zero `pip install`):

```bash
# 1. Run the built-in smoke demo (intentionally contains 1 missing cite, clichés, hedge stack, number dump)
python skills/bib-and-data-sync/scripts/score_tex.py examples/sample_draft.tex --bib examples/sample_refs.bib

# 2. Fingerprint your own approved writing to calibrate cadence
python skills/bib-and-data-sync/scripts/score_tex.py --fingerprint path/to/your_chapter.tex --save-baseline .voice-fingerprint.json

# 3. Audit a draft against your personal voice baseline, .bib, project labels, and LaTeX build logs
python skills/bib-and-data-sync/scripts/score_tex.py draft.tex --bib references.bib --project-root . --log main.log --blg main.blg --baseline .voice-fingerprint.json

# 4. Exempt domain-specific terminology for your field
python skills/bib-and-data-sync/scripts/score_tex.py draft.tex --bib references.bib --exempt landscape,robust

# 5. Audit an abstract for word cap, high-altitude number budget (<=4 numbers, <=2/sent), and acronym density
python skills/bib-and-data-sync/scripts/score_tex.py abstract.tex --abstract --max-words 250

# 6. Verify an edit did not drop any \cite, \ref, \label, \qty, \unit, or \ce macro
python skills/bib-and-data-sync/scripts/score_tex.py --diff-check before.tex after.tex

# 7. Run the automated plugin & scorer test suite
python -m unittest discover -s tests -v
```

---

## Repository Layout

```text
scientific-writing/
├── plugin.json                         # Native Antigravity plugin manifest
├── install.py                          # Zero-dependency installer for Antigravity, Claude Code, Codex & Cursor
├── LICENSE                             # MIT License
├── README.md                           # Documentation & quickstart
├── .github/workflows/ci.yml            # Automated manifest, adapter-sync & unit-test CI
├── rules/
│   ├── AGENTS.md                       # Always-on integrity, narrative & LaTeX safety rules
│   └── latex-prose.md                  # Glob-scoped (**/*.tex) anti-AI & anti-number-dumping rules
├── references/
│   └── rubric.md                       # Canonical 3-tier rubric, section profiles & convergence rules
├── agents/                             # 5 canonical tool-isolated subagents (Antigravity format)
│   ├── science-drafter.md
│   ├── rigor-auditor.md                # Read-only Technical Skeptic (inheritMcp: true)
│   ├── narrative-editor.md             # Read-only Senior Editor
│   ├── de-ai-editor.md
│   └── bib-and-data-sync.md            # BibTeX, logs & data verifier (inheritMcp: true)
├── adapters/                           # Pre-built compatibility layers (auto-synced via install.py --sync-adapters)
│   ├── README.md
│   ├── claude-code/                    # Claude Code agents (Read/Edit/Bash), rules & CLAUDE.md snippet
│   └── cursor/                         # Cursor .mdc rules (alwaysApply / globs)
├── skills/                             # 8 cross-agent slash-command & orchestrator skills
│   ├── abstract-architect/SKILL.md
│   ├── story-architect/SKILL.md
│   ├── science-drafter/SKILL.md
│   ├── rigor-auditor/SKILL.md
│   ├── narrative-editor/SKILL.md
│   ├── de-ai-editor/SKILL.md
│   ├── bib-and-data-sync/
│   │   ├── SKILL.md
│   │   └── scripts/score_tex.py        # Portable stdlib-only deterministic scorer
│   └── manuscript-pipeline/SKILL.md
├── templates/
│   ├── AGENTS.project.template.md      # Per-project adapter template
│   ├── abstract.template.md            # 5-beat high-altitude abstract blueprint
│   ├── voice-exemplar.template.md      # Author voice exemplar template
│   └── storyline.template.md           # Pre-draft figure-panel & paragraph contract template
├── examples/
│   ├── sample_draft.tex                # Synthetic demo file for testing score_tex.py
│   └── sample_refs.bib
└── tests/
    └── test_score_tex.py               # Manifest, adapter-sync, installer & scorer unit tests
```

---

## Recommended Global Companions (Outside This Plugin)

Install these globally in Antigravity so they stay available across all research projects:
* **Antigravity `scientific-literature` plugin:** PubMed, arXiv, OpenAlex, Europe PMC, bioRxiv, and full-text `citation-checker`.
* **Antigravity `Deep Review` plugin:** Interactive PDF margin comments, bounding-box highlights, and citation repair.
* **Zotero MCP (`~/.gemini/config/mcp_config.json`):** e.g., `54yyyu/zotero-mcp` (supports local Zotero desktop mode on laptops and Zotero Web API mode on headless Linux clusters) or `@oscardvs/zoteus`.
* **arXiv LaTeX MCP (optional):** `arxiv-latex-mcp` for reading raw LaTeX source from arXiv preprints.

---

## License

MIT — see [LICENSE](LICENSE).
