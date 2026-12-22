#!/usr/bin/env python3
"""Deterministic Tier-1 LaTeX, BibTeX, cadence, and anti-regression scorer.

Stdlib-only (Python 3.8+). Designed for the portable `scientific-writing`
Antigravity plugin so any LaTeX manuscript repository gets objective, zero-LLM
verification of citations, cross-references, banned AI clichés, number-density
clutter, author voice cadence, LaTeX build logs, and macro preservation.

Usage examples:
  python score_tex.py chapters/introduction.tex --bib references.bib --project-root .
  python score_tex.py frontmatter/abstract.tex --abstract --max-words 350
  python score_tex.py chapters/introduction.tex --bib references.bib --log main.log --blg main.blg
  python score_tex.py --fingerprint chapters/introduction.tex --save-baseline .voice-fingerprint.json
  python score_tex.py chapters/draft.tex --baseline .voice-fingerprint.json --bib references.bib
  python score_tex.py --diff-check before.tex after.tex
"""

from __future__ import annotations

import argparse
import collections
import glob
import json
import math
import os
import re
import statistics
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Constants & Regex Patterns
# ---------------------------------------------------------------------------

CITE_CMD_RE = re.compile(
    r"\\(?:(?:auto|paren|text|foot|full|smart|super|no)?[Cc]ite[pt]?|"
    r"[Cc]ite(?:alt|alp|author|year|title|num|s|ps|ts))\*?"
    r"(?:\[[^\]]*\]){0,2}\{([^}]*)\}",
    re.DOTALL,
)

LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_CMD_RE = re.compile(
    r"\\(?:eq|page|name|auto|[cC])?ref\*?\{([^}]+)\}"
)
TODO_RE = re.compile(r"\\todo(?:\[[^\]]*\])?\{([^}]*)\}", re.DOTALL)
QTY_RE = re.compile(r"\\qty(?:\[[^\]]*\])?\{([^}]*)\}\{([^}]*)\}")
UNIT_RE = re.compile(r"\\unit(?:\[[^\]]*\])?\{([^}]*)\}")
CE_RE = re.compile(r"\\ce\{([^}]*)\}")

BIB_ENTRY_RE = re.compile(
    r"@([A-Za-z]+)\s*[{(]\s*([^,\s}]+)\s*,", re.MULTILINE
)

NON_PROSE_ENVS = (
    "figure",
    "figure*",
    "table",
    "table*",
    "tabular",
    "tabular*",
    "tabularx",
    "longtable",
    "equation",
    "equation*",
    "align",
    "align*",
    "gather",
    "gather*",
    "multline",
    "multline*",
    "eqnarray",
    "eqnarray*",
    "lstlisting",
    "verbatim",
    "minted",
    "tikzpicture",
    "thebibliography",
    "algorithm",
    "algorithmic",
)

BANNED_SINGLE_WORDS: Dict[str, str] = {
    "delve": "banned LLM cliché",
    "delves": "banned LLM cliché",
    "delving": "banned LLM cliché",
    "underscore": "banned LLM cliché",
    "underscores": "banned LLM cliché",
    "underscoring": "banned LLM cliché",
    "pivotal": "banned LLM cliché",
    "tapestry": "banned LLM cliché",
    "realm": "banned LLM cliché",
    "landscape": "banned LLM cliché (ok only for literal free-energy landscape)",
    "testament": "banned LLM cliché",
    "intricate": "banned LLM cliché",
    "nuanced": "banned LLM cliché",
    "multifaceted": "banned LLM cliché",
    "comprehensive": "banned LLM cliché",
    "holistic": "banned LLM cliché",
    "streamline": "banned LLM cliché",
    "streamlines": "banned LLM cliché",
    "leverage": "banned LLM cliché",
    "leverages": "banned LLM cliché",
    "leveraging": "banned LLM cliché",
    "utilize": "banned LLM cliché (use 'use')",
    "utilizes": "banned LLM cliché (use 'uses')",
    "utilizing": "banned LLM cliché (use 'using')",
    "facilitate": "banned LLM cliché",
    "facilitates": "banned LLM cliché",
    "facilitating": "banned LLM cliché",
    "foster": "banned LLM cliché",
    "fosters": "banned LLM cliché",
    "robust": "check: allowed only for statistical/physical robustness",
    "cutting-edge": "banned hype cliché",
    "state-of-the-art": "check: allowed only when quantitatively benchmarked",
    "groundbreaking": "banned hype cliché",
    "revolutionary": "banned hype cliché",
    "paradigm-shifting": "banned hype cliché",
}

BANNED_PHRASES: List[Tuple[str, str]] = [
    (r"\bpave\s+the\s+way\b", "banned LLM phrase"),
    (r"\bpaves\s+the\s+way\b", "banned LLM phrase"),
    (r"\bshed(?:s|ding)?\s+light\s+on\b", "banned LLM phrase"),
    (r"\bplay(?:s|ing)?\s+a\s+(?:crucial|pivotal|vital|key)\s+role\b", "banned LLM phrase"),
    (r"\bit\s+is\s+(?:worth|important\s+to)\s+not(?:ing|e)\b", "throat-clearing filler"),
    (r"\bit\s+should\s+be\s+noted\b", "throat-clearing filler"),
    (r"(?:^|[.!?]\s+)(?:Importantly|Notably|Interestingly),", "throat-clearing opener"),
]

HEDGE_STACK_RE = re.compile(
    r"\b(?:may|might|could)\s+(?:potentially|possibly|likely|perhaps)\b|"
    r"\b(?:potentially|possibly)\s+(?:suggest|indicate|imply|reflect)s?\b",
    re.IGNORECASE,
)

PARTICIPIAL_TAIL_RE = re.compile(
    r"[,;]\s+(?:thereby|thus|hence)\s+[a-z]{3,}ing\b", re.IGNORECASE
)

TRANSITION_CRUTCH_RE = re.compile(
    r"^\s*(?:Moreover|Furthermore|Additionally|In addition),", re.IGNORECASE
)

NOMINALIZATION_RE = re.compile(
    r"\b[a-z]{4,}(?:tion|tions|ment|ments|ity|ities|ance|ances|ence|ences)\b",
    re.IGNORECASE,
)

# Abbreviations protected from triggering sentence splits.
ABBREV_PATTERNS = [
    r"\bFig\.", r"\bFigs\.", r"\bTab\.", r"\bTabs\.", r"\bEq\.", r"\bEqs\.",
    r"\bRef\.", r"\bRefs\.", r"\bSec\.", r"\bSecs\.", r"\bCh\.", r"\bApp\.",
    r"\bet\s+al\.", r"\be\.g\.", r"\bi\.e\.", r"\bvs\.", r"\bcf\.", r"\bca\.",
    r"\bapprox\.", r"\bDr\.", r"\bProf\.", r"\bNo\.", r"\bVol\.", r"\bp\.",
    r"\bpp\.", r"\bSupp\.", r"\bSuppl\.", r"\bSt\.",
]

# Numbers preceded by reference/structural nouns or inside protein/gene IDs
# (e.g., SARS-CoV-2, 70S, CDK2, domain 1) should not count as data dumps.
REF_NUMBER_PREFIX_RE = re.compile(
    r"\b(?:Fig(?:ure)?s?|Tab(?:le)?s?|Eq(?:uation)?s?|Sec(?:tion)?s?|"
    r"Ch(?:apter)?s?|App(?:endix)?|Ref(?:erence)?s?|Panel|Step|Stage|"
    r"Box|Scheme|Algorithm|Phase|AlphaFold|PDB|Model|Version|v|"
    r"hinge|domain|helix|helices|strand|subunit|cluster|complex|state|"
    r"site|chain|loop|region|site|isoform|type|class|tier|lens|cycle|"
    r"reviewer|dimension)\s*[~.\-]?\s*"
    r"[A-Za-z]?\d+(?:\.\d+)*",
    re.IGNORECASE,
)

# Protein/complex/chemical identifiers with embedded digits (SARS-CoV-2, 70S, CDK2, m6A).
BIO_ID_RE = re.compile(
    r"\b[A-Za-z][A-Za-z0-9]*-\d+[A-Za-z0-9-]*\b|"
    r"\b\d+(?:S|Fe-\d+S|Fe|S|kDa|MDa|bp|kb|nt|mer)\b|"
    r"\b[A-Za-z]+\d+[A-Za-z0-9]*\b"
)

RAW_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_\\-])(?:\d+(?:\.\d+)?%?)(?![A-Za-z0-9_])"
)

# Ignore physics/chemistry/energy landscape phrases when checking "landscape".
LITERAL_LANDSCAPE_RE = re.compile(
    r"\b(?:energy|free[- ]energy|folding|fitness|potential|conformational|"
    r"adaptive|mutational|rough|funnel(?:led|ed)?)\s+landscapes?\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def strip_comments(tex: str) -> str:
    """Remove unescaped LaTeX comments while preserving line count."""
    out_lines: List[str] = []
    for line in tex.splitlines():
        # Match first % not preceded by an odd number of backslashes.
        m = re.search(r"(?<!\\)(?:\\\\)*%", line)
        out_lines.append(line[: m.start()] if m else line)
    return "\n".join(out_lines)


def strip_non_prose_envs(tex: str) -> str:
    """Replace non-prose environments with blank lines to preserve line numbers."""
    result = tex
    for env in NON_PROSE_ENVS:
        escaped = re.escape(env)
        pattern = re.compile(
            rf"\\begin\{{{escaped}\}}.*?\\end\{{{escaped}\}}",
            re.DOTALL,
        )
        result = pattern.sub(lambda m: "\n" * m.group(0).count("\n"), result)
    return result


def clean_prose_fragment(text: str) -> str:
    """Convert LaTeX prose fragment into readable plain text for NLP stats."""
    s = text
    # Convert \qty{298}{\kelvin} -> 298 unit so it stays one number.
    s = QTY_RE.sub(r"\1 unit", s)
    s = UNIT_RE.sub("unit", s)
    s = CE_RE.sub(r"\1", s)
    # Unescape common LaTeX punctuation before stripping commands.
    s = s.replace(r"\%", "%").replace(r"\&", "&").replace(r"\_", "_")
    # Remove citations, labels, refs, todos, footnotes, section headers.
    s = CITE_CMD_RE.sub(" ", s)
    s = LABEL_RE.sub(" ", s)
    s = REF_CMD_RE.sub("Ref", s)
    s = TODO_RE.sub(" ", s)
    s = re.sub(
        r"\\(?:chapter|section|subsection|subsubsection|paragraph|subparagraph)"
        r"\*?(?:\[[^\]]*\])?\{[^}]*\}",
        " ",
        s,
    )
    # Remove display and inline math (including multi-line $...$).
    s = re.sub(r"\$\$.*?\$\$", " MATH ", s, flags=re.DOTALL)
    s = re.sub(r"\\\[.*?\\\]", " MATH ", s, flags=re.DOTALL)
    s = re.sub(r"\\\(.*?\\\)", " MATH ", s, flags=re.DOTALL)
    s = re.sub(r"(?<!\\)\$[^$]+\$", " MATH ", s, flags=re.DOTALL)
    # Unwrap simple text formatting commands (iteratively for nesting).
    unwrap_re = re.compile(
        r"\\(?:text(?:it|bf|rm|sf|tt|sc|normal)|emph|underline|mathrm|"
        r"mathbf|mathit|mbox|hbox)\{([^{}]*)\}"
    )
    for _ in range(4):
        new_s = unwrap_re.sub(r"\1", s)
        if new_s == s:
            break
        s = new_s
    # Remove remaining control commands with or without optional args.
    s = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?", " ", s)
    s = s.replace("~", " ").replace("{", " ").replace("}", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def split_sentences(prose: str) -> List[str]:
    """Split cleaned scientific prose into sentences safely."""
    if not prose.strip():
        return []
    protected = prose
    # Protect common scientific abbreviations and single-letter species names (E. coli).
    for pat in ABBREV_PATTERNS:
        protected = re.sub(
            pat, lambda m: m.group(0).replace(".", "<DOT>"), protected
        )
    protected = re.sub(
        r"\b([A-Z])\.\s+(?=[a-z])", r"\1<DOT> ", protected
    )
    # Protect decimal numbers like 2.4.
    protected = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", protected)
    raw_sents = re.split(
        r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])|(?<=[.!?][\"')\]])\s+(?=[A-Z0-9\"'(])",
        protected,
    )
    sentences: List[str] = []
    for sent in raw_sents:
        restored = sent.replace("<DOT>", ".").strip()
        words = re.findall(r"[A-Za-z0-9'-]+", restored)
        if len(words) >= 3:
            sentences.append(restored)
    return sentences


def count_prose_numbers(text: str) -> List[str]:
    """Count data-like inline numbers (excluding Ref/Fig numbers, bio IDs, & years)."""
    cleaned = REF_NUMBER_PREFIX_RE.sub(" REFNUM ", text)
    cleaned = BIO_ID_RE.sub(" BIOID ", cleaned)
    # Exclude standalone 4-digit years (1900-2099).
    nums: List[str] = []
    for m in RAW_NUMBER_RE.finditer(cleaned):
        val = m.group(0).strip()
        if re.fullmatch(r"(?:19|20)\d{2}", val):
            continue
        nums.append(val)
    return nums


def extract_citations(tex_no_comments: str) -> Tuple[List[str], List[Dict[str, object]]]:
    """Return all cited keys and decorative citation clusters (>=4 keys)."""
    all_keys: List[str] = []
    clusters: List[Dict[str, object]] = []
    for m in CITE_CMD_RE.finditer(tex_no_comments):
        raw = m.group(1)
        keys = [k.strip() for k in raw.split(",") if k.strip()]
        all_keys.extend(keys)
        line_no = tex_no_comments[: m.start()].count("\n") + 1
        clusters.append({"line": line_no, "keys": keys, "count": len(keys)})
    return all_keys, clusters


def parse_bib_files(bib_paths: Sequence[Path]) -> Set[str]:
    """Extract all BibTeX/biblatex entry keys from one or more .bib files."""
    keys: Set[str] = set()
    ignored_types = {"comment", "preamble", "string"}
    for bp in bib_paths:
        if not bp.exists():
            continue
        content = bp.read_text(encoding="utf-8", errors="replace")
        for m in BIB_ENTRY_RE.finditer(content):
            entry_type = m.group(1).lower()
            key = m.group(2).strip()
            if entry_type not in ignored_types and key:
                keys.add(key)
    return keys


def discover_project_labels(project_root: Optional[Path], target_files: Sequence[Path]) -> Set[str]:
    """Collect all \\label{} definitions across project .tex files."""
    labels: Set[str] = set()
    tex_files: Set[Path] = set(target_files)
    if project_root and project_root.exists():
        for p in project_root.rglob("*.tex"):
            # Skip agent plugin templates or hidden folders.
            parts = set(p.parts)
            if ".agents" in parts or "agent-plugins" in parts or ".git" in parts:
                continue
            tex_files.add(p)
    for tf in tex_files:
        if tf.exists():
            txt = strip_comments(tf.read_text(encoding="utf-8", errors="replace"))
            for m in LABEL_RE.finditer(txt):
                labels.add(m.group(1).strip())
    return labels


def audit_prose_issues(
    tex_no_comments: str,
    cluster_threshold: int = 4,
    max_nums_per_sentence: int = 4,
    max_nums_per_100w: float = 6.0,
    exempt_words: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """Run deterministic cliché, cadence, and number-density checks on prose."""
    prose_tex = strip_non_prose_envs(tex_no_comments)
    lines = prose_tex.splitlines()
    exempt = {w.lower() for w in (exempt_words or set())}

    cliche_hits: List[Dict[str, object]] = []
    hedge_hits: List[Dict[str, object]] = []
    participial_hits: List[Dict[str, object]] = []
    crutch_lines: List[int] = []

    # Line-by-line scan for exact line reporting.
    for idx, raw_line in enumerate(lines, start=1):
        # Skip pure LaTeX commands / preamble / section headers.
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("\\documentclass") or stripped.startswith("\\usepackage"):
            continue
        clean_line = clean_prose_fragment(raw_line)
        if not clean_line:
            continue

        # Single banned words (word boundary).
        for word, note in BANNED_SINGLE_WORDS.items():
            if word.lower() in exempt:
                continue
            pat = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
            for m in pat.finditer(clean_line):
                # Exempt literal "energy/folding/free-energy landscape".
                if word == "landscape":
                    ctx_start = max(0, m.start() - 30)
                    ctx_end = min(len(clean_line), m.end() + 10)
                    if LITERAL_LANDSCAPE_RE.search(clean_line[ctx_start:ctx_end]):
                        continue
                cliche_hits.append(
                    {
                        "line": idx,
                        "match": m.group(0),
                        "note": note,
                        "snippet": clean_line[max(0, m.start() - 25) : m.end() + 35],
                    }
                )

        # Banned multi-word phrases.
        for pat_str, note in BANNED_PHRASES:
            for m in re.finditer(pat_str, clean_line, re.IGNORECASE):
                cliche_hits.append(
                    {
                        "line": idx,
                        "match": m.group(0),
                        "note": note,
                        "snippet": clean_line[max(0, m.start() - 20) : m.end() + 35],
                    }
                )

        # Hedge stacking.
        for m in HEDGE_STACK_RE.finditer(clean_line):
            hedge_hits.append({"line": idx, "match": m.group(0), "snippet": clean_line[:100]})

        # Participial tails.
        for m in PARTICIPIAL_TAIL_RE.finditer(clean_line):
            participial_hits.append({"line": idx, "match": m.group(0), "snippet": clean_line[:100]})

        if TRANSITION_CRUTCH_RE.match(clean_line):
            crutch_lines.append(idx)

    # Paragraph-level & sentence-level cadence + number density with exact line offsets.
    all_sentences: List[str] = []
    sent_lengths: List[int] = []
    dense_sentences: List[Dict[str, object]] = []
    dense_paragraphs: List[Dict[str, object]] = []
    total_words = 0
    total_nominalizations = 0
    total_prose_numbers = 0

    for pm in re.finditer(r"(?:^|\n\s*\n)(.+?)(?=\n\s*\n|\Z)", prose_tex, re.DOTALL):
        para = pm.group(1)
        para_start_line = prose_tex[: pm.start(1)].count("\n") + 1
        cleaned_para = clean_prose_fragment(para)
        if not cleaned_para:
            continue
        para_words = re.findall(r"[A-Za-z0-9'-]+", cleaned_para)
        if len(para_words) < 10:
            continue
        total_words += len(para_words)
        total_nominalizations += len(NOMINALIZATION_RE.findall(cleaned_para))
        para_nums = count_prose_numbers(cleaned_para)
        total_prose_numbers += len(para_nums)

        if len(para_words) >= 40:
            nums_per_100 = (len(para_nums) / len(para_words)) * 100.0
            if nums_per_100 > max_nums_per_100w:
                dense_paragraphs.append(
                    {
                        "approx_line": para_start_line,
                        "words": len(para_words),
                        "number_count": len(para_nums),
                        "numbers_per_100w": round(nums_per_100, 2),
                        "sample_numbers": para_nums[:8],
                        "preview": cleaned_para[:120] + ("..." if len(cleaned_para) > 120 else ""),
                    }
                )

        sents = split_sentences(cleaned_para)
        for s in sents:
            all_sentences.append(s)
            w_count = len(re.findall(r"[A-Za-z0-9'-]+", s))
            sent_lengths.append(w_count)
            s_nums = count_prose_numbers(s)
            if len(s_nums) >= max_nums_per_sentence:
                dense_sentences.append(
                    {
                        "approx_line": para_start_line,
                        "number_count": len(s_nums),
                        "numbers": s_nums,
                        "sentence": s[:160] + ("..." if len(s) > 160 else ""),
                    }
                )

    n_sents = len(sent_lengths)
    mean_len = round(statistics.mean(sent_lengths), 2) if n_sents else 0.0
    median_len = round(statistics.median(sent_lengths), 2) if n_sents else 0.0
    sd_len = round(statistics.stdev(sent_lengths), 2) if n_sents >= 2 else 0.0
    pct_short = round(100.0 * sum(1 for x in sent_lengths if x < 15) / n_sents, 1) if n_sents else 0.0
    pct_long = round(100.0 * sum(1 for x in sent_lengths if x > 30) / n_sents, 1) if n_sents else 0.0
    nom_per_100 = round(100.0 * total_nominalizations / total_words, 2) if total_words else 0.0
    nums_per_100_all = round(100.0 * total_prose_numbers / total_words, 2) if total_words else 0.0

    # Check consecutive transition crutches (within 4 lines of each other).
    consecutive_crutches: List[Tuple[int, int]] = []
    for a, b in zip(crutch_lines, crutch_lines[1:]):
        if b - a <= 5:
            consecutive_crutches.append((a, b))

    return {
        "cadence": {
            "total_words": total_words,
            "sentence_count": n_sents,
            "mean_sentence_words": mean_len,
            "median_sentence_words": median_len,
            "sd_sentence_words": sd_len,
            "pct_short_under_15": pct_short,
            "pct_long_over_30": pct_long,
            "nominalizations_per_100w": nom_per_100,
            "numbers_per_100w": nums_per_100_all,
        },
        "cliches": cliche_hits,
        "hedge_stacks": hedge_hits,
        "participial_tails": participial_hits,
        "transition_crutch_lines": crutch_lines,
        "consecutive_transition_crutches": consecutive_crutches,
        "number_dump_sentences": dense_sentences,
        "number_dump_paragraphs": dense_paragraphs,
    }


def extract_braced_arg(text: str, open_brace_idx: int) -> Tuple[str, int]:
    """Return content inside balanced `{...}` starting at open_brace_idx and end index."""
    if open_brace_idx >= len(text) or text[open_brace_idx] != "{":
        return "", open_brace_idx
    depth = 0
    i = open_brace_idx
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_idx + 1 : i], i + 1
        i += 1
    return text[open_brace_idx + 1 :], len(text)


def extract_caption_body(fig_block: str) -> str:
    """Extract full LaTeX body of `\\caption[short]{full}` handling nested braces."""
    m = re.search(r"\\caption\*?", fig_block)
    if not m:
        return ""
    pos = m.end()
    # Skip whitespace and optional [...] short caption.
    while pos < len(fig_block) and fig_block[pos].isspace():
        pos += 1
    if pos < len(fig_block) and fig_block[pos] == "[":
        depth = 0
        while pos < len(fig_block):
            if fig_block[pos] == "[":
                depth += 1
            elif fig_block[pos] == "]":
                depth -= 1
                if depth == 0:
                    pos += 1
                    break
            pos += 1
        while pos < len(fig_block) and fig_block[pos].isspace():
            pos += 1
    if pos < len(fig_block) and fig_block[pos] == "{":
        body, _ = extract_braced_arg(fig_block, pos)
        return body.strip()
    return ""


def detect_caption_panels(raw_caption: str) -> List[str]:
    """Detect panel markers like (A), (B), (a), (b), \\textbf{a}, \\textbf{(A)}."""
    found: List[str] = []
    # 1. Explicit bold panel labels like \textbf{A}, \textbf{(a)}, \textbf{a.}
    bold_panels = re.findall(
        r"\\textbf\{\s*\(?([A-Ja-j])\)?[\.:]?\s*\}", raw_caption
    )
    # 2. Parenthesized single-letter panel markers like (A), (b), (A, B)
    paren_panels = re.findall(
        r"(?<![A-Za-z0-9])\(([A-Ja-j])\)(?=\s|[,.;:\-\u2013\u2014]|$)",
        raw_caption,
    )
    # Keep distinct letters preserving order (case-normalized to uppercase).
    candidates = bold_panels if bold_panels else paren_panels
    for ch in candidates:
        up = ch.upper()
        if up not in found:
            found.append(up)
    # Avoid single-letter false positives like "(a)" unless explicitly bold or >=2 panels starting at A.
    if not bold_panels and (len(found) < 2 or "A" not in found):
        return []
    return found


def audit_figures(
    tex_no_comments: str,
    file_name: str,
    max_panels: int = 6,
) -> Dict[str, object]:
    """Audit Main figures for Figure-Walk completeness, order, captions, and clutter."""
    fig_re = re.compile(
        r"\\begin\{figure\*?\}(.*?)\\end\{figure\*?\}", re.DOTALL
    )
    prose_only = strip_non_prose_envs(tex_no_comments)

    # Record first line where each label is referenced in main prose.
    first_prose_cite_line: Dict[str, int] = {}
    for rm in REF_CMD_RE.finditer(prose_only):
        line_no = prose_only[: rm.start()].count("\n") + 1
        for key in (k.strip() for k in rm.group(1).split(",") if k.strip()):
            if key not in first_prose_cite_line:
                first_prose_cite_line[key] = line_no

    figures: List[Dict[str, object]] = []
    uncited_figures: List[Dict[str, object]] = []
    overcrowded_figures: List[Dict[str, object]] = []
    missing_bold_titles: List[Dict[str, object]] = []

    for idx, fm in enumerate(fig_re.finditer(tex_no_comments), start=1):
        fig_line = tex_no_comments[: fm.start()].count("\n") + 1
        block = fm.group(1)
        lm = LABEL_RE.search(block)
        label = lm.group(1).strip() if lm else f"(unlabeled_fig_{idx})"
        raw_cap = extract_caption_body(block)

        # Check if caption begins with \textbf{...} declarative title.
        has_bold = False
        title_text = ""
        bm = re.match(r"^\s*\\textbf\{", raw_cap)
        if bm:
            has_bold = True
            bold_raw, _ = extract_braced_arg(raw_cap, bm.end() - 1)
            title_text = clean_prose_fragment(bold_raw)
        else:
            clean_cap = clean_prose_fragment(raw_cap)
            sents = split_sentences(clean_cap)
            title_text = sents[0] if sents else clean_cap[:120]

        panels = detect_caption_panels(raw_cap)
        cite_line = first_prose_cite_line.get(label) if lm else None
        entry: Dict[str, object] = {
            "index": idx,
            "file": file_name,
            "line": fig_line,
            "label": label,
            "has_label": bool(lm),
            "has_bold_title": has_bold,
            "title": title_text[:140],
            "panels": panels,
            "panel_count": len(panels),
            "first_cited_line": cite_line,
        }
        figures.append(entry)

        if lm and cite_line is None:
            uncited_figures.append(entry)
        if len(panels) > max_panels:
            overcrowded_figures.append(entry)
        if raw_cap and not has_bold:
            missing_bold_titles.append(entry)

    # Check whether cited figures appear in prose in the same order they are defined.
    out_of_order: List[Dict[str, object]] = []
    max_cite_line = -1
    prev_label = ""
    for f in figures:
        cl = f["first_cited_line"]
        if cl is None:
            continue
        if int(cl) < max_cite_line:
            out_of_order.append(
                {
                    "file": file_name,
                    "label": f["label"],
                    "first_cited_line": cl,
                    "after_label": prev_label,
                    "after_cited_line": max_cite_line,
                }
            )
        else:
            max_cite_line = int(cl)
            prev_label = str(f["label"])

    return {
        "figures": figures,
        "uncited_figures": uncited_figures,
        "out_of_order_figures": out_of_order,
        "overcrowded_figures": overcrowded_figures,
        "missing_bold_titles": missing_bold_titles,
    }


ABSTRACT_ENV_RE = re.compile(
    r"\\begin\{abstract\}(.*?)\\end\{abstract\}", re.DOTALL
)

ACRONYM_RE = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)?\b")
IGNORED_ACRONYMS = {"MATH", "REFNUM", "BIOID", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI"}


def run_abstract_audit(
    target_paths: Sequence[Path],
    max_words: int = 250,
    max_numbers: int = 4,
    max_nums_per_sentence: int = 2,
    max_acronyms: int = 5,
    exempt_words: Optional[Set[str]] = None,
) -> Dict[str, object]:
    """Run strict high-altitude deterministic audit tailored to scientific abstracts."""
    chunks: List[str] = []
    extracted_env = False
    for tp in target_paths:
        raw = strip_comments(tp.read_text(encoding="utf-8", errors="replace"))
        am = ABSTRACT_ENV_RE.search(raw)
        if am:
            chunks.append(am.group(1))
            extracted_env = True
        else:
            chunks.append(raw)

    abstract_tex = "\n\n".join(chunks)
    cites_in_abstract, _ = extract_citations(abstract_tex)
    todos = [
        {"line": abstract_tex[: m.start()].count("\n") + 1, "text": m.group(1).strip()}
        for m in TODO_RE.finditer(abstract_tex)
    ]

    prose_clean = clean_prose_fragment(strip_non_prose_envs(abstract_tex))
    words = re.findall(r"[A-Za-z0-9'-]+", prose_clean)
    word_count = len(words)
    sents = split_sentences(prose_clean)
    sent_lengths = [len(re.findall(r"[A-Za-z0-9'-]+", s)) for s in sents]

    all_numbers = count_prose_numbers(prose_clean)
    dense_sentences: List[Dict[str, object]] = []
    for idx, s in enumerate(sents, start=1):
        s_nums = count_prose_numbers(s)
        if len(s_nums) > max_nums_per_sentence:
            dense_sentences.append(
                {
                    "sentence_index": idx,
                    "number_count": len(s_nums),
                    "numbers": s_nums,
                    "sentence": s[:180] + ("..." if len(s) > 180 else ""),
                }
            )

    # Distinct acronyms in prose (preserve first-seen order).
    acronyms: List[str] = []
    for m in ACRONYM_RE.finditer(prose_clean):
        tok = m.group(0)
        if tok in IGNORED_ACRONYMS or tok in acronyms:
            continue
        acronyms.append(tok)

    prose_audit = audit_prose_issues(
        abstract_tex,
        max_nums_per_sentence=max_nums_per_sentence + 1,
        exempt_words=exempt_words,
    )

    over_word_limit = word_count > max_words
    number_dump = (len(all_numbers) > max_numbers) or (len(dense_sentences) > 0)
    acronym_overload = len(acronyms) > max_acronyms

    p1_issues = (
        int(over_word_limit)
        + int(number_dump)
        + len(prose_audit["cliches"])
        + len(prose_audit["hedge_stacks"])
        + len(prose_audit["participial_tails"])
    )
    gate_status = "WARN (Tighten Abstract)" if p1_issues > 0 else "PASS"

    mean_len = round(statistics.mean(sent_lengths), 2) if sent_lengths else 0.0
    sd_len = round(statistics.stdev(sent_lengths), 2) if len(sent_lengths) >= 2 else 0.0
    pct_short = (
        round(100.0 * sum(1 for x in sent_lengths if x < 15) / len(sent_lengths), 1)
        if sent_lengths
        else 0.0
    )

    return {
        "mode": "abstract",
        "files": [str(p) for p in target_paths],
        "extracted_abstract_env": extracted_env,
        "thresholds": {
            "max_words": max_words,
            "max_numbers": max_numbers,
            "max_nums_per_sentence": max_nums_per_sentence,
            "max_acronyms": max_acronyms,
        },
        "summary": {
            "gate_status": gate_status,
            "p1_warnings": p1_issues,
            "word_count": word_count,
            "over_word_limit": over_word_limit,
            "sentence_count": len(sents),
            "mean_sentence_words": mean_len,
            "sd_sentence_words": sd_len,
            "pct_short_under_15": pct_short,
            "total_numbers": len(all_numbers),
            "number_dump": number_dump,
            "dense_sentence_count": len(dense_sentences),
            "acronym_count": len(acronyms),
            "acronym_overload": acronym_overload,
            "citations_in_abstract": len(cites_in_abstract),
            "todo_count": len(todos),
            "cliche_count": len(prose_audit["cliches"]),
            "hedge_stack_count": len(prose_audit["hedge_stacks"]),
            "participial_tail_count": len(prose_audit["participial_tails"]),
        },
        "numbers": all_numbers,
        "dense_sentences": dense_sentences,
        "acronyms": acronyms,
        "citations_in_abstract": cites_in_abstract,
        "todos": todos,
        "cliches": prose_audit["cliches"],
        "hedge_stacks": prose_audit["hedge_stacks"],
        "participial_tails": prose_audit["participial_tails"],
    }


def parse_build_logs(log_path: Optional[Path], blg_path: Optional[Path]) -> Dict[str, object]:
    """Parse LaTeX .log and Biber/BibTeX .blg for warnings and errors."""
    result: Dict[str, object] = {
        "undefined_citations": [],
        "undefined_references": [],
        "overfull_hbox_count": 0,
        "blg_warnings": [],
        "blg_errors": [],
    }
    if log_path and log_path.exists():
        txt = log_path.read_text(encoding="utf-8", errors="replace")
        undef_cites = sorted(
            set(
                re.findall(
                    r"Citation [`']([^']+)' .*? undefined|"
                    r"The following entry could not be found\s*\n\s*in the database:\s*\n\s*([^\s]+)",
                    txt,
                )
            )
        )
        flat_cites = sorted({a or b for a, b in undef_cites if a or b})
        undef_refs = sorted(
            set(re.findall(r"Reference [`']([^']+)' .*? undefined", txt))
        )
        overfull = len(re.findall(r"Overfull \\hbox", txt))
        result["undefined_citations"] = flat_cites
        result["undefined_references"] = undef_refs
        result["overfull_hbox_count"] = overfull

    if blg_path and blg_path.exists():
        txt = blg_path.read_text(encoding="utf-8", errors="replace")
        warns = [ln.strip() for ln in txt.splitlines() if "WARN -" in ln or "Warning--" in ln]
        errs = [ln.strip() for ln in txt.splitlines() if "ERROR -" in ln]
        result["blg_warnings"] = warns[:30]
        result["blg_errors"] = errs[:30]

    return result


def extract_protected_tokens(tex: str) -> Dict[str, collections.Counter]:
    """Extract multisets of protected LaTeX tokens for anti-regression diffing."""
    clean = strip_comments(tex)
    cites, _ = extract_citations(clean)
    refs: List[str] = []
    for m in REF_CMD_RE.finditer(clean):
        refs.extend([r.strip() for r in m.group(1).split(",") if r.strip()])
    labels = [m.group(1).strip() for m in LABEL_RE.finditer(clean)]
    qtys = [f"{m.group(1)}|{m.group(2)}" for m in QTY_RE.finditer(clean)]
    units = [m.group(1).strip() for m in UNIT_RE.finditer(clean)]
    ces = [m.group(1).strip() for m in CE_RE.finditer(clean)]
    todos = [m.group(1).strip() for m in TODO_RE.finditer(clean)]
    return {
        "citations": collections.Counter(cites),
        "refs": collections.Counter(refs),
        "labels": collections.Counter(labels),
        "qty": collections.Counter(qtys),
        "unit": collections.Counter(units),
        "ce": collections.Counter(ces),
        "todo": collections.Counter(todos),
    }


def run_diff_check(before_path: Path, after_path: Path) -> Dict[str, object]:
    """Compare protected LaTeX macros before and after an editorial pass."""
    before_toks = extract_protected_tokens(before_path.read_text(encoding="utf-8", errors="replace"))
    after_toks = extract_protected_tokens(after_path.read_text(encoding="utf-8", errors="replace"))
    diffs: Dict[str, Dict[str, List[str]]] = {}
    p0_drops = 0
    for cat in before_toks:
        dropped = list((before_toks[cat] - after_toks[cat]).elements())
        added = list((after_toks[cat] - before_toks[cat]).elements())
        if dropped or added:
            diffs[cat] = {"dropped": dropped, "added": added}
            if cat != "todo" and dropped:
                p0_drops += len(dropped)
    return {
        "mode": "diff-check",
        "before": str(before_path),
        "after": str(after_path),
        "p0_dropped_protected_tokens": p0_drops,
        "status": "PASS" if p0_drops == 0 else "FAIL",
        "changes": diffs,
    }


def format_markdown_report(report: Dict[str, object]) -> str:
    """Render a concise, human-readable Markdown Tier-1 scorecard."""
    if report.get("mode") == "diff-check":
        lines = [
            f"## Tier-1 Macro Anti-Regression Check: **{report['status']}**",
            f"- Before: `{report['before']}`",
            f"- After: `{report['after']}`",
            f"- Dropped protected tokens (P0): **{report['p0_dropped_protected_tokens']}**",
        ]
        changes = report.get("changes", {})
        if not changes:
            lines.append("- All protected citations, refs, labels, units, and chemical macros preserved identically.")
        else:
            for cat, ch in changes.items():
                if ch["dropped"]:
                    lines.append(f"- **DROPPED `{cat}`:** {', '.join(f'`{x}`' for x in ch['dropped'])}")
                if ch["added"]:
                    lines.append(f"- Added `{cat}`: {', '.join(f'`{x}`' for x in ch['added'])}")
        return "\n".join(lines)

    if report.get("mode") == "abstract":
        s = report["summary"]
        t = report["thresholds"]
        word_gate = "PASS" if not s["over_word_limit"] else f"P1 OVER (max {t['max_words']})"
        num_gate = (
            "PASS"
            if not s["number_dump"]
            else f"P1 NUMBER DUMP (max {t['max_numbers']} total, {t['max_nums_per_sentence']}/sent)"
        )
        acr_gate = "PASS" if not s["acronym_overload"] else f"P2 JARGON (max {t['max_acronyms']})"
        cliche_gate = (
            "PASS"
            if (s["cliche_count"] + s["hedge_stack_count"] + s["participial_tail_count"]) == 0
            else "P1 WARN"
        )
        lines = [
            f"## Tier-1 Abstract Scorecard: **{s['gate_status']}**",
            f"- Target file(s): {', '.join(f'`{f}`' for f in report['files'])}",
            "",
            "| Check | Count / Value | Budget / Gate |",
            "| :--- | :--- | :--- |",
            f"| Word count | **{s['word_count']}** ({s['sentence_count']} sentences) | {word_gate} |",
            f"| Inline key numbers (total / dense sentences) | **{s['total_numbers']}** / {s['dense_sentence_count']} | {num_gate} |",
            f"| Distinct acronyms | {s['acronym_count']} | {acr_gate} |",
            f"| Citations in abstract | {s['citations_in_abstract']} | {'PASS' if s['citations_in_abstract'] == 0 else 'P2 CHECK VENUE'} |",
            f"| Unresolved `\\todo` markers | {s['todo_count']} | {'PASS' if s['todo_count'] == 0 else 'P1 INFO'} |",
            f"| Banned clichés / hedge stacks / participial tails | {s['cliche_count']} / {s['hedge_stack_count']} / {s['participial_tail_count']} | {cliche_gate} |",
            f"| Cadence (mean ± SD words; % <15w) | {s['mean_sentence_words']} ± {s['sd_sentence_words']}; **{s['pct_short_under_15']}%** | info |",
        ]
        if report["numbers"]:
            lines.append(f"\n- **Inline numbers detected:** {', '.join(f'`{n}`' for n in report['numbers'])}")
        if report["dense_sentences"]:
            lines.append("\n### Abstract Number-Dense Sentences (Simplify to Headline Contrast)")
            for ds in report["dense_sentences"]:
                lines.append(
                    f"- Sentence {ds['sentence_index']} ({ds['number_count']} numbers: {', '.join(ds['numbers'])}) — *\"{ds['sentence']}\"*")
        if report["acronyms"]:
            lines.append(f"\n- **Distinct acronyms detected ({len(report['acronyms'])}):** {', '.join(f'`{a}`' for a in report['acronyms'])}")
        if report["cliches"]:
            lines.append("\n### Banned Clichés / Filler Hits")
            for h in report["cliches"]:
                lines.append(f"- Line {h['line']} **`{h['match']}`** ({h['note']}) — *\"{h['snippet']}\"*")
        if report["hedge_stacks"] or report["participial_tails"]:
            lines.append("\n### Hedge Stacks & Participial Tails")
            for h in report["hedge_stacks"]:
                lines.append(f"- Line {h['line']} hedge stack **`{h['match']}`**")
            for h in report["participial_tails"]:
                lines.append(f"- Line {h['line']} participial tail **`{h['match']}`**")
        return "\n".join(lines)

    if report.get("mode") == "fingerprint":
        c = report["baseline"]
        lines = [
            "## Author Voice Cadence Fingerprint",
            f"- Files analyzed: {', '.join(f'`{f}`' for f in report['files'])}",
            f"- Prose words: **{c['total_words']}** ({c['sentence_count']} sentences)",
            f"- Mean sentence length: **{c['mean_sentence_words']}** words (median {c['median_sentence_words']}, SD {c['sd_sentence_words']})",
            f"- Short sentences (<15 words): **{c['pct_short_under_15']}%** | Long (>30 words): **{c['pct_long_over_30']}%**",
            f"- Nominalizations / 100 words: **{c['nominalizations_per_100w']}**",
            f"- Inline prose numbers / 100 words: **{c['numbers_per_100w']}**",
        ]
        if report.get("saved_to"):
            lines.append(f"- Saved baseline JSON to: `{report['saved_to']}`")
        return "\n".join(lines)

    s = report["summary"]
    lines = [
        f"## Tier-1 Deterministic Scorecard: **{s['gate_status']}**",
        f"- Target file(s): {', '.join(f'`{f}`' for f in report['files'])}",
        "",
        "| Check | Count / Value | Gate |",
        "| :--- | :--- | :--- |",
        f"| Missing BibTeX keys | {s['missing_citations']} | {'PASS' if s['missing_citations'] == 0 else 'P0 FAIL'} |",
        f"| Unresolved `\\ref`/`\\Cref` labels | {s['unresolved_refs']} | {'PASS' if s['unresolved_refs'] == 0 else 'P0 FAIL'} |",
        f"| Unresolved `\\todo` markers | {s['todo_count']} | {'PASS' if s['todo_count'] == 0 else 'P1 INFO'} |",
        f"| Banned clichés & filler | {s['cliche_count']} | {'PASS' if s['cliche_count'] == 0 else 'P1 WARN'} |",
        f"| Hedge stacks / participial tails | {s['hedge_stack_count']} / {s['participial_tail_count']} | {'PASS' if (s['hedge_stack_count'] + s['participial_tail_count']) == 0 else 'P1 WARN'} |",
        f"| Decorative citation clusters (>={report['thresholds']['cluster_threshold']} keys) | {s['decorative_cluster_count']} | {'PASS' if s['decorative_cluster_count'] == 0 else 'P2 CHECK'} |",
        f"| Number-dump warnings (sentences / paragraphs) | {s['number_dump_sentences']} / {s['number_dump_paragraphs']} | {'PASS' if (s['number_dump_sentences'] + s['number_dump_paragraphs']) == 0 else 'P2 TRIAGE'} |",
        f"| Figure-Walk checks (total; uncited / out-of-order / >{report['thresholds']['max_panels']} panels / no bold title) | {s['figure_count']}; {s['uncited_figures']} / {s['out_of_order_figures']} / {s['overcrowded_figures']} / {s['missing_bold_titles']} | {'PASS' if (s['uncited_figures'] + s['out_of_order_figures'] + s['overcrowded_figures']) == 0 else ('P1 UNCITED' if s['uncited_figures'] > 0 else 'P2 FIGURE')} |",
        f"| Cadence (mean ± SD words; % <15w) | {s['mean_sentence_words']} ± {s['sd_sentence_words']}; **{s['pct_short_under_15']}%** | {s['cadence_note']} |",
    ]

    if report.get("baseline_comparison"):
        bc = report["baseline_comparison"]
        lines.append(
            f"| Voice baseline delta (mean words / % short) | {bc['delta_mean_words']:+.1f}w / {bc['delta_pct_short']:+.1f}% | vs. author fingerprint |"
        )

    if report["missing_citations"]:
        lines.append("\n### P0 Missing BibTeX Keys")
        lines.append(", ".join(f"`{k}`" for k in report["missing_citations"]))

    if report["unresolved_refs"]:
        lines.append("\n### P0 Unresolved Cross-References")
        lines.append(", ".join(f"`{r}`" for r in report["unresolved_refs"]))

    if report["todos"]:
        lines.append("\n### Open `\\todo` Verification Items")
        for td in report["todos"][:20]:
            lines.append(f"- `{td['file']}:{td['line']}`: {td['text']}")

    if report["cliches"]:
        lines.append("\n### Banned Clichés / Filler Hits")
        for h in report["cliches"][:25]:
            lines.append(f"- `{h['file']}:{h['line']}` **`{h['match']}`** ({h['note']}) — *\"{h['snippet']}\"*")

    if report["hedge_stacks"] or report["participial_tails"]:
        lines.append("\n### Hedge Stacks & Participial Tails")
        for h in report["hedge_stacks"][:10]:
            lines.append(f"- `{h['file']}:{h['line']}` hedge stack **`{h['match']}`**")
        for h in report["participial_tails"][:10]:
            lines.append(f"- `{h['file']}:{h['line']}` participial tail **`{h['match']}`**")

    if report["decorative_clusters"]:
        lines.append("\n### Decorative Citation Clusters (Verify Per-Paper Grounding)")
        for cl in report["decorative_clusters"][:15]:
            lines.append(f"- `{cl['file']}:{cl['line']}` ({cl['count']} keys): `{', '.join(cl['keys'])}`")

    if report["number_dump_sentences"] or report["number_dump_paragraphs"]:
        lines.append("\n### Number-Density Warnings (Consider Main-vs-SI / Figure Triage)")
        for ds in report["number_dump_sentences"][:10]:
            lines.append(
                f"- Sentence `{ds['file']}:~{ds['approx_line']}` ({ds['number_count']} inline numbers: {', '.join(ds['numbers'][:6])}) — *\"{ds['sentence']}\"*")
        for dp in report["number_dump_paragraphs"][:10]:
            lines.append(
                f"- Paragraph `{dp['file']}:~{dp['approx_line']}` ({dp['numbers_per_100w']}/100w, {dp['number_count']} numbers in {dp['words']}w)"
            )

    if report.get("figures"):
        lines.append("\n### Figure-Walk Spine (Read Titles Alone to Test Main Story)")
        for fig in report["figures"]:
            p_str = f"{fig['panel_count']} panels [{', '.join(fig['panels'])}]" if fig["panel_count"] else "single/unlettered"
            bold_flag = "bold title" if fig["has_bold_title"] else "NO bold title"
            cite_flag = f"first cited L{fig['first_cited_line']}" if fig["first_cited_line"] else "**UNCITED**"
            lines.append(
                f"- `{fig['file']}:{fig['line']}` `{fig['label']}` ({p_str}, {bold_flag}, {cite_flag}) — *\"{fig['title']}\"*")
        if report["out_of_order_figures"]:
            lines.append("\n#### Out-of-Order First Figure Citations (P2)")
            for o in report["out_of_order_figures"]:
                lines.append(
                    f"- `{o['label']}` first cited at L{o['first_cited_line']} before `{o['after_label']}` (L{o['after_cited_line']})"
                )
        if report["overcrowded_figures"]:
            lines.append("\n#### Overcrowded Main Figures (Consider Moving Control Panels to SI)")
            for ov in report["overcrowded_figures"]:
                lines.append(
                    f"- `{ov['label']}` has {ov['panel_count']} panels ({', '.join(ov['panels'])})"
                )

    if report.get("build_logs"):
        bl = report["build_logs"]
        if bl["undefined_citations"] or bl["undefined_references"] or bl["blg_errors"] or bl["blg_warnings"]:
            lines.append("\n### LaTeX Build Log Audit (`.log` / `.blg`)")
            if bl["undefined_citations"]:
                lines.append(f"- Undefined citations in `.log`: {', '.join(f'`{c}`' for c in bl['undefined_citations'])}")
            if bl["undefined_references"]:
                lines.append(f"- Undefined refs in `.log`: {', '.join(f'`{r}`' for r in bl['undefined_references'])}")
            if bl["blg_errors"]:
                lines.append(f"- Biber/BibTeX errors: {len(bl['blg_errors'])}")
            if bl["blg_warnings"]:
                lines.append(f"- Biber/BibTeX warnings: {len(bl['blg_warnings'])} (first: `{bl['blg_warnings'][0]}`)")
            lines.append(f"- Overfull `\\hbox` warnings in `.log`: {bl['overfull_hbox_count']}")

    if report.get("unused_bib_keys") is not None:
        unused = report["unused_bib_keys"]
        lines.append(f"\n### Unused BibTeX Keys (Scoped to Target Files): {len(unused)}")
        if unused:
            preview = ", ".join(f"`{k}`" for k in unused[:20])
            suffix = f" ... (+{len(unused) - 20} more)" if len(unused) > 20 else ""
            lines.append(preview + suffix)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Tier-1 LaTeX/BibTeX/cadence/anti-regression scorer."
    )
    parser.add_argument("files", nargs="*", help="Target .tex file(s) to score or fingerprint.")
    parser.add_argument("--bib", action="append", default=[], help="Path to .bib file (repeatable).")
    parser.add_argument("--project-root", help="Project root used to scan all \\label{} definitions.")
    parser.add_argument("--log", help="Optional LaTeX .log file to audit.")
    parser.add_argument("--blg", help="Optional Biber/BibTeX .blg file to audit.")
    parser.add_argument("--check-unused", action="store_true", help="Report BibTeX keys unused in target files.")
    parser.add_argument("--cluster-threshold", type=int, default=4, help="Citation cluster size warning threshold (default: 4).")
    parser.add_argument("--max-panels", type=int, default=6, help="Max panels per main figure before clutter warning (default: 6).")
    parser.add_argument("--abstract", action="store_true", help="Run strict high-altitude Abstract audit (word cap, <=4 inline numbers, <=2/sentence, acronym density).")
    parser.add_argument("--max-words", type=int, default=250, help="Word-count limit in --abstract mode (default: 250; use 350 for dissertations).")
    parser.add_argument("--max-abstract-numbers", type=int, default=4, help="Max total inline numbers in --abstract mode (default: 4).")
    parser.add_argument("--max-abstract-acronyms", type=int, default=5, help="Max distinct acronyms in --abstract mode (default: 5).")
    parser.add_argument("--exempt", default="", help="Comma-separated banned words to exempt for your field (e.g. 'landscape,robust').")
    parser.add_argument("--fingerprint", action="store_true", help="Compute author voice cadence baseline from target file(s).")
    parser.add_argument("--save-baseline", help="Save --fingerprint JSON output to this path.")
    parser.add_argument("--baseline", help="Compare cadence against a saved --fingerprint JSON file.")
    parser.add_argument("--diff-check", nargs=2, metavar=("BEFORE", "AFTER"), help="Verify protected macros between two .tex snapshots.")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format (default: markdown).")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on P1 warnings as well as P0 blockers.")

    args = parser.parse_args(argv)

    # Mode 1: Macro-preservation diff check
    if args.diff_check:
        report = run_diff_check(Path(args.diff_check[0]), Path(args.diff_check[1]))
        if args.format == "json":
            print(json.dumps(report, indent=2))
        else:
            print(format_markdown_report(report))
        return 0 if report["status"] == "PASS" else 1

    # Expand file globs for Windows PowerShell compatibility.
    target_paths: List[Path] = []
    for raw in args.files:
        expanded = glob.glob(raw)
        if expanded:
            target_paths.extend(Path(p) for p in sorted(expanded))
        else:
            target_paths.append(Path(raw))

    if not target_paths:
        parser.error("Provide at least one .tex file or use --diff-check BEFORE AFTER.")

    missing_files = [str(p) for p in target_paths if not p.exists()]
    if missing_files:
        print(f"Error: file(s) not found: {', '.join(missing_files)}", file=sys.stderr)
        return 2

    # Mode 2: Strict High-Altitude Abstract Audit
    if args.abstract:
        exempt_set = {w.strip().lower() for w in args.exempt.split(",") if w.strip()}
        abs_report = run_abstract_audit(
            target_paths,
            max_words=args.max_words,
            max_numbers=args.max_abstract_numbers,
            max_acronyms=args.max_abstract_acronyms,
            exempt_words=exempt_set,
        )
        if args.format == "json":
            print(json.dumps(abs_report, indent=2))
        else:
            print(format_markdown_report(abs_report))
        if args.strict and abs_report["summary"]["p1_warnings"] > 0:
            return 1
        return 0

    # Mode 3: Author Voice Fingerprinting
    if args.fingerprint:
        combined_tex = "\n\n".join(
            strip_comments(p.read_text(encoding="utf-8", errors="replace"))
            for p in target_paths
        )
        prose_stats = audit_prose_issues(combined_tex)
        fp_report = {
            "mode": "fingerprint",
            "files": [str(p) for p in target_paths],
            "baseline": prose_stats["cadence"],
            "saved_to": args.save_baseline,
        }
        if args.save_baseline:
            Path(args.save_baseline).write_text(
                json.dumps(prose_stats["cadence"], indent=2), encoding="utf-8"
            )
        if args.format == "json":
            print(json.dumps(fp_report, indent=2))
        else:
            print(format_markdown_report(fp_report))
        return 0

    # Mode 3: Full Tier-1 Audit
    bib_paths = [Path(b) for b in args.bib]
    bib_keys = parse_bib_files(bib_paths) if bib_paths else set()
    project_root = Path(args.project_root) if args.project_root else None
    all_labels = discover_project_labels(project_root, target_paths)

    cited_keys: Set[str] = set()
    unresolved_refs: Set[str] = set()
    todos: List[Dict[str, object]] = []
    cliches: List[Dict[str, object]] = []
    hedge_stacks: List[Dict[str, object]] = []
    participial_tails: List[Dict[str, object]] = []
    decorative_clusters: List[Dict[str, object]] = []
    number_dump_sentences: List[Dict[str, object]] = []
    number_dump_paragraphs: List[Dict[str, object]] = []
    figures: List[Dict[str, object]] = []
    uncited_figures: List[Dict[str, object]] = []
    out_of_order_figures: List[Dict[str, object]] = []
    overcrowded_figures: List[Dict[str, object]] = []
    missing_bold_titles: List[Dict[str, object]] = []
    combined_prose_tex: List[str] = []

    for tp in target_paths:
        raw_tex = tp.read_text(encoding="utf-8", errors="replace")
        clean_tex = strip_comments(raw_tex)
        combined_prose_tex.append(clean_tex)

        keys, clusters = extract_citations(clean_tex)
        cited_keys.update(keys)
        for cl in clusters:
            if int(cl["count"]) >= args.cluster_threshold:
                cl["file"] = tp.name
                decorative_clusters.append(cl)

        for m in REF_CMD_RE.finditer(clean_tex):
            for ref_key in (r.strip() for r in m.group(1).split(",") if r.strip()):
                if ref_key not in all_labels:
                    unresolved_refs.add(ref_key)

        for m in TODO_RE.finditer(clean_tex):
            line_no = clean_tex[: m.start()].count("\n") + 1
            todos.append({"file": tp.name, "line": line_no, "text": m.group(1).strip()})

        exempt_set = {w.strip().lower() for w in args.exempt.split(",") if w.strip()}
        prose_audit = audit_prose_issues(
            clean_tex,
            cluster_threshold=args.cluster_threshold,
            exempt_words=exempt_set,
        )
        for h in prose_audit["cliches"]:
            h["file"] = tp.name
            cliches.append(h)
        for h in prose_audit["hedge_stacks"]:
            h["file"] = tp.name
            hedge_stacks.append(h)
        for h in prose_audit["participial_tails"]:
            h["file"] = tp.name
            participial_tails.append(h)
        for ds in prose_audit["number_dump_sentences"]:
            ds["file"] = tp.name
            number_dump_sentences.append(ds)
        for dp in prose_audit["number_dump_paragraphs"]:
            dp["file"] = tp.name
            number_dump_paragraphs.append(dp)

        fig_audit = audit_figures(clean_tex, tp.name, max_panels=args.max_panels)
        figures.extend(fig_audit["figures"])
        uncited_figures.extend(fig_audit["uncited_figures"])
        out_of_order_figures.extend(fig_audit["out_of_order_figures"])
        overcrowded_figures.extend(fig_audit["overcrowded_figures"])
        missing_bold_titles.extend(fig_audit["missing_bold_titles"])

    agg_cadence = audit_prose_issues("\n\n".join(combined_prose_tex))["cadence"]
    missing_citations = sorted(k for k in cited_keys if k not in bib_keys) if bib_paths else []
    unused_bib_keys = sorted(k for k in bib_keys if k not in cited_keys) if (bib_paths and args.check_unused) else None

    build_logs = None
    if args.log or args.blg:
        build_logs = parse_build_logs(
            Path(args.log) if args.log else None,
            Path(args.blg) if args.blg else None,
        )

    baseline_comparison = None
    cadence_note = "OK (>=30% <15w)" if agg_cadence["pct_short_under_15"] >= 30.0 else "P2 rhythm (<30% short)"
    if args.baseline and Path(args.baseline).exists():
        base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        d_mean = agg_cadence["mean_sentence_words"] - float(base.get("mean_sentence_words", 0.0))
        d_short = agg_cadence["pct_short_under_15"] - float(base.get("pct_short_under_15", 0.0))
        baseline_comparison = {
            "baseline_mean_words": base.get("mean_sentence_words"),
            "baseline_pct_short": base.get("pct_short_under_15"),
            "delta_mean_words": round(d_mean, 2),
            "delta_pct_short": round(d_short, 1),
        }
        cadence_note = "Aligned with voice" if abs(d_short) <= 10.0 else "Drifts from voice"

    p0_count = len(missing_citations) + len(unresolved_refs)
    if build_logs:
        p0_count += len(build_logs["undefined_citations"]) + len(build_logs["undefined_references"])
    p1_count = len(cliches) + len(hedge_stacks) + len(participial_tails) + len(uncited_figures)

    gate_status = "FAIL (P0 Blockers)" if p0_count > 0 else ("WARN (P1 Style/Clichés)" if p1_count > 0 else "PASS")

    report = {
        "mode": "audit",
        "files": [str(p) for p in target_paths],
        "thresholds": {
            "cluster_threshold": args.cluster_threshold,
            "max_panels": args.max_panels,
        },
        "summary": {
            "gate_status": gate_status,
            "p0_blockers": p0_count,
            "p1_warnings": p1_count,
            "missing_citations": len(missing_citations),
            "unresolved_refs": len(unresolved_refs),
            "todo_count": len(todos),
            "cliche_count": len(cliches),
            "hedge_stack_count": len(hedge_stacks),
            "participial_tail_count": len(participial_tails),
            "decorative_cluster_count": len(decorative_clusters),
            "number_dump_sentences": len(number_dump_sentences),
            "number_dump_paragraphs": len(number_dump_paragraphs),
            "figure_count": len(figures),
            "uncited_figures": len(uncited_figures),
            "out_of_order_figures": len(out_of_order_figures),
            "overcrowded_figures": len(overcrowded_figures),
            "missing_bold_titles": len(missing_bold_titles),
            "mean_sentence_words": agg_cadence["mean_sentence_words"],
            "sd_sentence_words": agg_cadence["sd_sentence_words"],
            "pct_short_under_15": agg_cadence["pct_short_under_15"],
            "cadence_note": cadence_note,
        },
        "cadence": agg_cadence,
        "baseline_comparison": baseline_comparison,
        "missing_citations": missing_citations,
        "unresolved_refs": sorted(unresolved_refs),
        "todos": todos,
        "cliches": cliches,
        "hedge_stacks": hedge_stacks,
        "participial_tails": participial_tails,
        "decorative_clusters": decorative_clusters,
        "number_dump_sentences": number_dump_sentences,
        "number_dump_paragraphs": number_dump_paragraphs,
        "figures": figures,
        "uncited_figures": uncited_figures,
        "out_of_order_figures": out_of_order_figures,
        "overcrowded_figures": overcrowded_figures,
        "missing_bold_titles": missing_bold_titles,
        "build_logs": build_logs,
        "unused_bib_keys": unused_bib_keys,
    }

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown_report(report))

    if p0_count > 0:
        return 1
    if args.strict and p1_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
