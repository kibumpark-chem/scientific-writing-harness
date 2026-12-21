"""Unit tests for the portable Scientific Writing Harness plugin and score_tex.py.

Run from the plugin root:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCORE_SCRIPT = (
    PLUGIN_ROOT / "skills" / "bib-and-data-sync" / "scripts" / "score_tex.py"
)
SAMPLE_TEX = PLUGIN_ROOT / "examples" / "sample_draft.tex"
SAMPLE_BIB = PLUGIN_ROOT / "examples" / "sample_refs.bib"

ALLOWED_PLUGIN_JSON_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}


class PluginManifestTests(unittest.TestCase):
    """Validate Antigravity plugin schema and frontmatter contracts."""

    def test_plugin_json_schema(self) -> None:
        manifest = json.loads(
            (PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["name"], "scientific-writing")
        self.assertTrue(manifest.get("description"))
        unknown = set(manifest.keys()) - ALLOWED_PLUGIN_JSON_KEYS
        self.assertEqual(unknown, set(), f"Unexpected plugin.json keys: {unknown}")

    def test_skills_frontmatter_matches_folder(self) -> None:
        skill_files = sorted((PLUGIN_ROOT / "skills").glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skill_files), 7)
        for sf in skill_files:
            txt = sf.read_text(encoding="utf-8")
            m = re.match(r"^---\r?\n(.*?)\r?\n---", txt, re.S)
            self.assertIsNotNone(m, f"Missing YAML frontmatter in {sf}")
            fm = m.group(1)
            nm = re.search(r"^name:\s*(\S+)", fm, re.M)
            self.assertIsNotNone(nm, f"Missing name in {sf}")
            self.assertEqual(nm.group(1), sf.parent.name)
            self.assertRegex(fm, r"(?m)^description:\s*.+")

    def test_agents_frontmatter(self) -> None:
        agent_files = sorted((PLUGIN_ROOT / "agents").glob("*.md"))
        self.assertGreaterEqual(len(agent_files), 5)
        for af in agent_files:
            txt = af.read_text(encoding="utf-8")
            m = re.match(r"^---\r?\n(.*?)\r?\n---", txt, re.S)
            self.assertIsNotNone(m, f"Missing YAML frontmatter in {af}")
            fm = m.group(1)
            nm = re.search(r"^name:\s*(\S+)", fm, re.M)
            self.assertIsNotNone(nm)
            self.assertEqual(nm.group(1), af.stem)
            self.assertIn("subagent: true", fm)
            self.assertIn("tools:", fm)

    def test_read_only_auditors_have_no_write_tools(self) -> None:
        for ro_name in ("rigor-auditor.md", "narrative-editor.md"):
            txt = (PLUGIN_ROOT / "agents" / ro_name).read_text(encoding="utf-8")
            m = re.match(r"^---\r?\n(.*?)\r?\n---", txt, re.S)
            self.assertIsNotNone(m)
            fm = m.group(1)
            for forbidden in ("edit_file", "write_file", "run_command"):
                self.assertNotIn(
                    forbidden, fm, f"Read-only agent {ro_name} must not grant {forbidden}"
                )


class ScoreTexTests(unittest.TestCase):
    """Validate deterministic Tier-1 checks in score_tex.py."""

    def _run_scorer(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCORE_SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_sample_draft_detects_all_intentional_issues(self) -> None:
        proc = self._run_scorer(
            str(SAMPLE_TEX),
            "--bib",
            str(SAMPLE_BIB),
            "--format",
            "json",
        )
        # Missing citation triggers exit code 1 (P0 blocker).
        self.assertEqual(proc.returncode, 1, proc.stderr)
        data = json.loads(proc.stdout)

        # Missing citation caught, valid labels resolved.
        self.assertEqual(data["missing_citations"], ["missing2026key"])
        self.assertEqual(data["unresolved_refs"], [])

        # Todo marker caught.
        self.assertEqual(data["summary"]["todo_count"], 1)

        # Banned clichés, hedge stack, participial tail caught.
        matched_words = {c["match"].lower() for c in data["cliches"]}
        self.assertIn("delve", matched_words)
        self.assertIn("intricate", matched_words)
        self.assertIn("pivotal", matched_words)
        # Literal "free-energy landscape" must NOT be flagged as an AI cliché.
        self.assertNotIn("landscape", matched_words)

        self.assertGreaterEqual(data["summary"]["hedge_stack_count"], 1)
        self.assertGreaterEqual(data["summary"]["participial_tail_count"], 1)

        # Decorative 4-key cluster caught.
        self.assertEqual(data["summary"]["decorative_cluster_count"], 1)

        # Number-dumping sentence caught, while Hsp70/CDK2/SARS-CoV-2/70S is NOT.
        self.assertEqual(data["summary"]["number_dump_sentences"], 1)
        flagged = data["number_dump_sentences"][0]["sentence"]
        self.assertIn("condition A", flagged)
        self.assertNotIn("SARS-CoV-2", flagged)

    def test_exempt_flag_skips_specified_words(self) -> None:
        proc = self._run_scorer(
            str(SAMPLE_TEX),
            "--bib",
            str(SAMPLE_BIB),
            "--exempt",
            "delve,intricate,pivotal",
            "--format",
            "json",
        )
        data = json.loads(proc.stdout)
        matched_words = {c["match"].lower() for c in data["cliches"]}
        for w in ("delve", "intricate", "pivotal"):
            self.assertNotIn(w, matched_words)

    def test_fingerprint_mode(self) -> None:
        proc = self._run_scorer("--fingerprint", str(SAMPLE_TEX), "--format", "json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["mode"], "fingerprint")
        self.assertGreater(data["baseline"]["total_words"], 50)
        self.assertGreater(data["baseline"]["sentence_count"], 3)

    def test_diff_check_catches_dropped_citation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            before = pathlib.Path(tmp) / "before.tex"
            after = pathlib.Path(tmp) / "after.tex"
            before.write_text(
                r"We measured \qty{298}{\kelvin} (\Cref{fig:a}).\cite{k1, k2}",
                encoding="utf-8",
            )
            after.write_text(
                r"We measured \qty{298}{\kelvin} (\Cref{fig:a}).\cite{k1}",
                encoding="utf-8",
            )
            proc = self._run_scorer(
                "--diff-check", str(before), str(after), "--format", "json"
            )
            self.assertEqual(proc.returncode, 1)
            data = json.loads(proc.stdout)
            self.assertEqual(data["status"], "FAIL")
            self.assertEqual(data["changes"]["citations"]["dropped"], ["k2"])


if __name__ == "__main__":
    unittest.main()
