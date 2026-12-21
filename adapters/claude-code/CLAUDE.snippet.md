# Optional CLAUDE.md Snippet

If you installed this harness globally (`python install.py --target claude-code`),
Claude Code automatically loads `~/.claude/agents/`, `~/.claude/skills/`, and
`~/.claude/rules/`. Add this short block to your manuscript repository's
`CLAUDE.md` so Claude Code also reads your thin per-project `AGENTS.md`:

```markdown
## Scientific Manuscript Context
@AGENTS.md
```
