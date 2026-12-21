#!/usr/bin/env python3
"""Cross-platform installer & adapter generator for Scientific Writing Harness.

Stdlib-only (Python 3.8+). Supports installing the canonical Antigravity plugin
into:
  - antigravity  (~/.gemini/config/plugins/scientific-writing or <project>/.agents/plugins/scientific-writing)
  - claude-code  (~/.claude/ or <project>/.claude/ -> agents, skills, rules)
  - codex        (~/.codex/skills/ or <project>/.codex/skills/ + AGENTS.md guidance)
  - cursor       (<project>/.cursor/rules/*.mdc + <project>/.agents/skills/)

Also provides `--sync-adapters` to regenerate pre-built files under `adapters/`
directly from the canonical `agents/` and `rules/` sources so there is a single
source of truth with zero drift.

Usage:
  python install.py --target antigravity [--project PATH] [--dry-run]
  python install.py --target claude-code [--project PATH] [--dry-run]
  python install.py --target codex [--project PATH] [--dry-run]
  python install.py --target cursor --project PATH [--dry-run]
  python install.py --sync-adapters
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import sys
from typing import Dict, List, Optional, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent

# Map Antigravity native tool names to Claude Code native tool names.
AGY_TO_CLAUDE_TOOLS: Dict[str, List[str]] = {
    "read_file": ["Read", "Grep", "Glob"],
    "edit_file": ["Edit"],
    "write_file": ["Write"],
    "run_command": ["Bash"],
    "search_web": ["WebSearch", "WebFetch"],
    "send_message": [],
}

SKIP_COPY_NAMES = {".git", "__pycache__", ".pytest_cache", ".DS_Store", "Thumbs.db"}


def parse_frontmatter(md_text: str) -> Tuple[str, str]:
    """Split optional YAML frontmatter block from Markdown body."""
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", md_text, re.S)
    if not m:
        return "", md_text
    return m.group(1), m.group(2)


def extract_yaml_scalar(fm: str, key: str) -> str:
    """Extract a single-line or folded (>-) YAML scalar string."""
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        m = re.match(rf"^{re.escape(key)}:\s*(.*)$", line)
        if not m:
            continue
        val = m.group(1).strip()
        if val in (">-", ">", "|-", "|"):
            parts: List[str] = []
            for cont in lines[i + 1 :]:
                if cont.startswith("  ") or cont.startswith("\t"):
                    parts.append(cont.strip())
                elif cont.strip() == "":
                    parts.append("")
                else:
                    break
            return " ".join(p for p in parts if p).strip()
        return val.strip("\"'")
    return ""


def extract_yaml_list(fm: str, key: str) -> List[str]:
    """Extract a YAML list under `key:` (block or inline `[a, b]`)."""
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        m = re.match(rf"^{re.escape(key)}:\s*(.*)$", line)
        if not m:
            continue
        rest = m.group(1).strip()
        if rest.startswith("[") and rest.endswith("]"):
            return [x.strip().strip("\"'") for x in rest[1:-1].split(",") if x.strip()]
        items: List[str] = []
        for cont in lines[i + 1 :]:
            im = re.match(r"^\s+-\s+(.+)$", cont)
            if im:
                items.append(im.group(1).strip().strip("\"'"))
            elif cont.strip() == "":
                continue
            else:
                break
        return items
    return []


def convert_agent_to_claude(agent_md: str) -> str:
    """Convert canonical Antigravity agent markdown to Claude Code subagent format."""
    fm, body = parse_frontmatter(agent_md)
    name = extract_yaml_scalar(fm, "name")
    desc = extract_yaml_scalar(fm, "description")
    agy_tools = extract_yaml_list(fm, "tools")

    claude_tools: List[str] = []
    for t in agy_tools:
        for mapped in AGY_TO_CLAUDE_TOOLS.get(t, []):
            if mapped not in claude_tools:
                claude_tools.append(mapped)

    # Adapt tool-name mentions inside body text cleanly for Claude Code.
    body_cc = body.replace("via `run_command`", "via `Bash`")
    tools_str = ", ".join(claude_tools) if claude_tools else "Read, Grep, Glob"

    return (
        "---\n"
        f"name: {name}\n"
        f"description: {desc}\n"
        f"tools: {tools_str}\n"
        "---\n\n"
        + body_cc.lstrip("\r\n")
    )


def convert_latex_rule_to_claude(rule_md: str) -> str:
    """Convert Antigravity glob rule to Claude Code `.claude/rules/` format."""
    _, body = parse_frontmatter(rule_md)
    return (
        "---\n"
        "paths:\n"
        '  - "**/*.tex"\n'
        "---\n\n"
        + body.lstrip("\r\n")
    )


def convert_rule_to_cursor_mdc(rule_md: str, description: str, always_apply: bool, globs: str = "") -> str:
    """Convert Markdown rule to Cursor `.cursor/rules/*.mdc` format."""
    _, body = parse_frontmatter(rule_md)
    header = [
        "---",
        f"description: {description}",
    ]
    if globs:
        header.append(f'globs: "{globs}"')
    header.append(f"alwaysApply: {'true' if always_apply else 'false'}")
    header.append("---")
    return "\n".join(header) + "\n\n" + body.lstrip("\r\n")


def render_adapter_files() -> Dict[pathlib.Path, str]:
    """Generate all derived adapter file contents from canonical sources."""
    outputs: Dict[pathlib.Path, str] = {}

    # 1. Claude Code agents
    for agent_path in sorted((REPO_ROOT / "agents").glob("*.md")):
        src = agent_path.read_text(encoding="utf-8")
        dest = REPO_ROOT / "adapters" / "claude-code" / "agents" / agent_path.name
        outputs[dest] = convert_agent_to_claude(src)

    # 2. Claude Code rules
    agents_rule = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
    latex_rule = (REPO_ROOT / "rules" / "latex-prose.md").read_text(encoding="utf-8")
    outputs[REPO_ROOT / "adapters" / "claude-code" / "rules" / "scientific-integrity.md"] = agents_rule
    outputs[REPO_ROOT / "adapters" / "claude-code" / "rules" / "latex-prose.md"] = convert_latex_rule_to_claude(latex_rule)

    # 3. Cursor .mdc rules
    outputs[REPO_ROOT / "adapters" / "cursor" / "rules" / "scientific-integrity.mdc"] = convert_rule_to_cursor_mdc(
        agents_rule,
        description="Global scientific writing integrity, backbone-first narrative, Main-vs-SI triage, and LaTeX safety rules.",
        always_apply=True,
    )
    outputs[REPO_ROOT / "adapters" / "cursor" / "rules" / "latex-prose.mdc"] = convert_rule_to_cursor_mdc(
        latex_rule,
        description="LaTeX prose anti-AI style, Given->New flow, and anti-number-dumping rules.",
        always_apply=False,
        globs="**/*.tex",
    )

    return outputs


def sync_adapters(dry_run: bool = False) -> None:
    """Write pre-built adapter files under `adapters/` from canonical sources."""
    rendered = render_adapter_files()
    for dest, content in rendered.items():
        rel = dest.relative_to(REPO_ROOT)
        if dry_run:
            print(f"[dry-run] write {rel}")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with open(dest, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content)
            print(f"synced {rel}")


def copy_tree_clean(src: pathlib.Path, dst: pathlib.Path, dry_run: bool) -> None:
    """Copy directory tree excluding VCS/cache directories."""
    if dry_run:
        print(f"[dry-run] copy {src.relative_to(REPO_ROOT)} -> {dst}")
        return
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns(*SKIP_COPY_NAMES),
    )
    print(f"copied {src.relative_to(REPO_ROOT)} -> {dst}")


def write_text_safe(dest: pathlib.Path, content: str, dry_run: bool) -> None:
    if dry_run:
        print(f"[dry-run] write {dest}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    print(f"wrote {dest}")


def install_antigravity(base_dir: Optional[pathlib.Path], dry_run: bool) -> None:
    if base_dir:
        dest = base_dir / ".agents" / "plugins" / "scientific-writing"
    else:
        dest = pathlib.Path.home() / ".gemini" / "config" / "plugins" / "scientific-writing"

    if dest.resolve() == REPO_ROOT.resolve():
        print(f"Already located at target path: {dest}")
        return

    if dry_run:
        print(f"[dry-run] install Antigravity plugin -> {dest}")
        return

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(
        REPO_ROOT,
        dest,
        ignore=shutil.ignore_patterns(*SKIP_COPY_NAMES, "adapters", "tests"),
    )
    print(f"Installed Antigravity plugin -> {dest}")
    print("Reload Antigravity / VS Code to activate all 7 slash commands and 5 subagents.")


def install_claude_code(base_dir: Optional[pathlib.Path], dry_run: bool) -> None:
    root = (base_dir / ".claude") if base_dir else (pathlib.Path.home() / ".claude")

    # 1. Converted Claude Code subagents
    for agent_path in sorted((REPO_ROOT / "agents").glob("*.md")):
        converted = convert_agent_to_claude(agent_path.read_text(encoding="utf-8"))
        write_text_safe(root / "agents" / agent_path.name, converted, dry_run)

    # 2. Rules (.claude/rules/)
    agents_rule = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
    latex_rule = (REPO_ROOT / "rules" / "latex-prose.md").read_text(encoding="utf-8")
    write_text_safe(root / "rules" / "scientific-integrity.md", agents_rule, dry_run)
    write_text_safe(
        root / "rules" / "latex-prose.md",
        convert_latex_rule_to_claude(latex_rule),
        dry_run,
    )

    # 3. Skills + bundled score_tex.py + shared references/templates
    for skill_dir in sorted((REPO_ROOT / "skills").iterdir()):
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
            copy_tree_clean(skill_dir, root / "skills" / skill_dir.name, dry_run)
    copy_tree_clean(REPO_ROOT / "references", root / "references", dry_run)
    copy_tree_clean(REPO_ROOT / "templates", root / "templates", dry_run)

    print(f"\nClaude Code installation target: {root}")
    print("Note: Your existing CLAUDE.md was not modified. Optionally reference project AGENTS.md from CLAUDE.md.")


def install_codex(base_dir: Optional[pathlib.Path], dry_run: bool) -> None:
    root = (base_dir / ".codex") if base_dir else (pathlib.Path.home() / ".codex")

    for skill_dir in sorted((REPO_ROOT / "skills").iterdir()):
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
            copy_tree_clean(skill_dir, root / "skills" / skill_dir.name, dry_run)
    copy_tree_clean(REPO_ROOT / "references", root / "references", dry_run)
    copy_tree_clean(REPO_ROOT / "templates", root / "templates", dry_run)
    copy_tree_clean(REPO_ROOT / "agents", root / "scientific-writing-agents", dry_run)

    # Never overwrite an existing user AGENTS.md; place alongside as scientific-writing-guardrails.md.
    agents_rule = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
    latex_rule = (REPO_ROOT / "rules" / "latex-prose.md").read_text(encoding="utf-8")
    _, latex_body = parse_frontmatter(latex_rule)
    combined = agents_rule.rstrip() + "\n\n---\n\n" + latex_body.lstrip()
    write_text_safe(root / "scientific-writing-rules.md", combined, dry_run)

    print(f"\nCodex installation target: {root}")
    print("Tip: Append or reference `scientific-writing-rules.md` from your `~/.codex/AGENTS.md` or project `AGENTS.md`.")


def install_cursor(base_dir: Optional[pathlib.Path], dry_run: bool) -> None:
    if not base_dir:
        print("Error: --project PATH is required for Cursor (Cursor rules live in <project>/.cursor/rules/).", file=sys.stderr)
        sys.exit(2)

    rendered = render_adapter_files()
    for fname in ("scientific-integrity.mdc", "latex-prose.mdc"):
        src_key = REPO_ROOT / "adapters" / "cursor" / "rules" / fname
        write_text_safe(base_dir / ".cursor" / "rules" / fname, rendered[src_key], dry_run)

    # Also copy skills & scorer under .agents/skills/ (Cursor supports Agent Skills).
    for skill_dir in sorted((REPO_ROOT / "skills").iterdir()):
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
            copy_tree_clean(skill_dir, base_dir / ".agents" / "skills" / skill_dir.name, dry_run)
    copy_tree_clean(REPO_ROOT / "references", base_dir / ".agents" / "references", dry_run)
    copy_tree_clean(REPO_ROOT / "templates", base_dir / ".agents" / "templates", dry_run)

    print(f"\nCursor installation target: {base_dir}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install Scientific Writing Harness for Antigravity, Claude Code, Codex, or Cursor."
    )
    parser.add_argument(
        "--target",
        choices=("antigravity", "claude-code", "codex", "cursor"),
        help="Target agent platform to install into.",
    )
    parser.add_argument(
        "--project",
        type=pathlib.Path,
        help="Optional project directory for workspace-scoped install (default: global user config; required for cursor).",
    )
    parser.add_argument(
        "--sync-adapters",
        action="store_true",
        help="Regenerate pre-built files in adapters/ from canonical agents/ and rules/.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview files that would be written without modifying disk.",
    )

    args = parser.parse_args(argv)
    if not args.target and not args.sync_adapters:
        parser.error("Specify --target <platform> or --sync-adapters.")

    if args.sync_adapters:
        sync_adapters(dry_run=args.dry_run)

    if args.target == "antigravity":
        install_antigravity(args.project, dry_run=args.dry_run)
    elif args.target == "claude-code":
        install_claude_code(args.project, dry_run=args.dry_run)
    elif args.target == "codex":
        install_codex(args.project, dry_run=args.dry_run)
    elif args.target == "cursor":
        install_cursor(args.project, dry_run=args.dry_run)

    return 0


if __name__ == "__main__":
    sys.exit(main())
