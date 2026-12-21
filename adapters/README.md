# Cross-Agent Compatibility Adapters

The root of this repository is a **native Google Antigravity plugin** (`plugin.json`, `agents/`, `skills/`, `rules/`). Because `skills/*/SKILL.md`, `references/rubric.md`, `rules/AGENTS.md`, and `score_tex.py` follow open standards, this `adapters/` folder + `install.py` makes the exact same harness work cleanly in **Claude Code**, **OpenAI Codex**, and **Cursor** without breaking Antigravity discovery.

## Supported Platforms

| Platform | Subagent Tool Isolation | Rules Format | Install Command |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** (Native) | Full (`agents/*.md`, `read_file` / `edit_file` allowlists) | `rules/AGENTS.md` + `rules/latex-prose.md` (`trigger: glob`) | `git clone <url> ~/.gemini/config/plugins/scientific-writing` |
| **Claude Code** | Full (`adapters/claude-code/agents/*.md`, `Read`/`Grep`/`Glob` read-only allowlists) | `.claude/rules/` (`paths: ["**/*.tex"]`) | `python install.py --target claude-code` *(or `--project <repo>`)* |
| **OpenAI Codex** | Skills + protocol prompts (`~/.codex/skills/`) | `AGENTS.md` | `python install.py --target codex` *(or `--project <repo>`)* |
| **Cursor** | Skills + rules (`.agents/skills/`) | `.cursor/rules/*.mdc` (`alwaysApply` / `globs`) | `python install.py --target cursor --project <repo>` |
| **Standalone CLI / CI** | N/A (`score_tex.py` runs directly with Python 3.8+) | N/A | `python skills/bib-and-data-sync/scripts/score_tex.py ...` |

## Keeping Adapters in Sync (Maintainers)

`adapters/claude-code/` and `adapters/cursor/` are generated directly from the canonical `agents/*.md` and `rules/*.md` files so there is zero drift. After editing any canonical agent or rule, run:

```bash
python install.py --sync-adapters
python -m unittest discover -s tests -v
```
