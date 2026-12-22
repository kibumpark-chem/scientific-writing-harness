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
        self.assertGreaterEqual(len(skill_files), 8)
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

    def test_figure_walk_audit_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tex = pathlib.Path(tmp) / "figs.tex"
            tex.write_text(
                r"""
We first discuss the second figure (\Cref{fig:two}) before returning to the
first figure (\Cref{fig:one}).

\begin{figure}[tbp]
  \caption{\textbf{First bold assertion.} (A) Setup. (B) Result.}
  \label{fig:one}
\end{figure}

\begin{figure}[tbp]
  \caption{Descriptive label without bold title. (A) a (B) b (C) c (D) d (E) e (F) f (G) g.}
  \label{fig:two}
\end{figure}

\begin{figure}[tbp]
  \caption{\textbf{Orphan figure never cited in text.}}
  \label{fig:orphan}
\end{figure}
""",
                encoding="utf-8",
            )
            proc = self._run_scorer(str(tex), "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["figure_count"], 3)
            self.assertEqual(data["summary"]["uncited_figures"], 1)
            self.assertEqual(data["uncited_figures"][0]["label"], "fig:orphan")
            self.assertEqual(data["summary"]["out_of_order_figures"], 1)
            self.assertEqual(data["summary"]["overcrowded_figures"], 1)
            self.assertEqual(data["overcrowded_figures"][0]["label"], "fig:two")
            self.assertEqual(data["summary"]["missing_bold_titles"], 1)
            self.assertEqual(data["figures"][0]["panels"], ["A", "B"])
            self.assertTrue(data["figures"][0]["has_bold_title"])

    def test_abstract_mode_catches_number_dump_and_passes_clean_abstract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_abs = pathlib.Path(tmp) / "bad_abs.tex"
            bad_abs.write_text(
                r"""
\begin{abstract}
Cells require protein folding across complex pathways. However, kinetic traps
limit autonomous folding in vivo. Here we apply ABC, DEF, GHI, JKL, MNO, and
PQR analysis across six conditions. We observed yields of 12.1\%, 24.5\%,
38.9\%, 51.2\%, and 74.8\% at 298 K across 120 trials.\cite{smith2022folding}
This study delves into intricate mechanisms.
\end{abstract}
""",
                encoding="utf-8",
            )
            proc = self._run_scorer(
                str(bad_abs), "--abstract", "--max-words", "60", "--strict", "--format", "json"
            )
            self.assertEqual(proc.returncode, 1)
            data = json.loads(proc.stdout)
            self.assertTrue(data["extracted_abstract_env"])
            self.assertTrue(data["summary"]["number_dump"])
            self.assertGreater(data["summary"]["total_numbers"], 4)
            self.assertGreaterEqual(data["summary"]["dense_sentence_count"], 1)
            self.assertTrue(data["summary"]["acronym_overload"])
            self.assertEqual(data["summary"]["citations_in_abstract"], 1)
            self.assertGreaterEqual(data["summary"]["cliche_count"], 1)

            good_abs = pathlib.Path(tmp) / "good_abs.tex"
            good_abs.write_text(
                r"""
Living cells rely on molecular chaperones to prevent misfolding during protein
synthesis, yet how non-ATPase hold-and-release factors steer nascent chains
remains unclear. Here we combine all-atom folding simulations with kinetic
modeling to show that transient capture selectively destabilizes off-pathway
intermediates. Hold-and-release binding restores native yield from 18\% to 74\%
without requiring ATP hydrolysis. These results define a general physical
principle for energy-free kinetic editing during co-translational biogenesis.
""",
                encoding="utf-8",
            )
            proc2 = self._run_scorer(
                str(good_abs), "--abstract", "--max-words", "250", "--strict", "--format", "json"
            )
            self.assertEqual(proc2.returncode, 0, proc2.stderr)
            data2 = json.loads(proc2.stdout)
            self.assertEqual(data2["summary"]["gate_status"], "PASS")
            self.assertEqual(data2["summary"]["total_numbers"], 2)
            self.assertFalse(data2["summary"]["number_dump"])
            self.assertFalse(data2["summary"]["acronym_overload"])


class AdapterAndInstallerTests(unittest.TestCase):
    """Validate cross-agent compatibility adapters and install.py."""

    def test_adapters_are_in_sync_with_canonical_sources(self) -> None:
        sys.path.insert(0, str(PLUGIN_ROOT))
        import install  # type: ignore

        expected = install.render_adapter_files()
        self.assertGreaterEqual(len(expected), 9)
        for path, content in expected.items():
            self.assertTrue(path.exists(), f"Missing adapter file: {path}")
            actual = path.read_text(encoding="utf-8").replace("\r\n", "\n")
            self.assertEqual(
                actual,
                content.replace("\r\n", "\n"),
                f"Adapter out of sync ({path}); run `python install.py --sync-adapters`",
            )

    def test_claude_code_read_only_auditors_have_no_write_tools(self) -> None:
        for ro_name in ("rigor-auditor.md", "narrative-editor.md"):
            txt = (
                PLUGIN_ROOT / "adapters" / "claude-code" / "agents" / ro_name
            ).read_text(encoding="utf-8")
            m = re.match(r"^---\r?\n(.*?)\r?\n---", txt, re.S)
            self.assertIsNotNone(m)
            fm = m.group(1)
            tm = re.search(r"(?m)^tools:\s*(.+)$", fm)
            self.assertIsNotNone(tm, f"Missing tools field in {ro_name}")
            tools_set = {t.strip() for t in tm.group(1).split(",") if t.strip()}
            for forbidden in ("Edit", "Write", "Bash"):
                self.assertNotIn(
                    forbidden,
                    tools_set,
                    f"Claude Code read-only agent {ro_name} must not grant {forbidden}",
                )

    def test_installer_project_mode_all_targets(self) -> None:
        install_script = PLUGIN_ROOT / "install.py"
        for target in ("antigravity", "claude-code", "codex", "cursor"):
            with tempfile.TemporaryDirectory() as tmp:
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(install_script),
                        "--target",
                        target,
                        "--project",
                        tmp,
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"{target} failed: {proc.stderr}")
                tmp_path = pathlib.Path(tmp)
                if target == "antigravity":
                    self.assertTrue(
                        (tmp_path / ".agents" / "plugins" / "scientific-writing" / "plugin.json").exists()
                    )
                elif target == "claude-code":
                    self.assertTrue(
                        (tmp_path / ".claude" / "agents" / "rigor-auditor.md").exists()
                    )
                    self.assertTrue(
                        (tmp_path / ".claude" / "rules" / "latex-prose.md").exists()
                    )
                    self.assertTrue(
                        (tmp_path / ".claude" / "skills" / "manuscript-pipeline" / "SKILL.md").exists()
                    )
                elif target == "codex":
                    self.assertTrue(
                        (tmp_path / ".codex" / "skills" / "bib-and-data-sync" / "scripts" / "score_tex.py").exists()
                    )
                    self.assertTrue(
                        (tmp_path / ".codex" / "scientific-writing-rules.md").exists()
                    )
                elif target == "cursor":
                    self.assertTrue(
                        (tmp_path / ".cursor" / "rules" / "latex-prose.mdc").exists()
                    )
                    self.assertTrue(
                        (tmp_path / ".agents" / "skills" / "story-architect" / "SKILL.md").exists()
                    )


if __name__ == "__main__":
    unittest.main()
