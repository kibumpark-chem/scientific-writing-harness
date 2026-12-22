---
name: abstract-architect
description: >-
  Drafts or audits scientific manuscript and dissertation abstracts around a
  clear 5-beat backbone story at high conceptual altitude—allowing 1-3 decisive
  key numbers while stripping number dumps, micro-method clutter, jargon
  overload, and AI clichés. Runs score_tex.py --abstract and verifies every
  claim against the main manuscript. Invoke via /abstract-architect.
---

# Abstract Architect (`/abstract-architect`)

Build or audit a crisp, high-altitude abstract that communicates the paper's
overall message and backbone story cleanly—keeping only 1–3 decisive key
numbers and cutting granular details that overwhelm readers.

## Modes
* **Audit Mode** (existing `abstract.tex` or `\begin{abstract}...\end{abstract}`):
  Read-only diagnostic scorecard, altitude check, and surgical tightening plan.
* **Draft / Rewrite Mode** (from main chapters, Figure-Walk Spine, or notes):
  5-Beat blueprint -> grounded abstract draft -> deterministic `--abstract`
  verification.

---

## Procedure

### 1. Load Project Context & Target Word Budget
1. Read the active repository's root `AGENTS.md` (if present) to determine
   whether this is a **journal article** (default cap: `250` words) or a
   **PhD dissertation** (default cap: `350` words), plus any venue constraints
   (e.g., whether citations are disallowed in the abstract).
2. Read [abstract.template.md](../../templates/abstract.template.md) and the
   Abstract profile in [rubric.md](../../references/rubric.md).

### 2. Run Deterministic Abstract Check (Audit Mode & Post-Draft)
Run [score_tex.py](../bib-and-data-sync/scripts/score_tex.py) in `--abstract`
mode on the abstract `.tex` file (pass `--max-words 350` for dissertations or
the journal's limit, e.g., `--max-words 200` / `250`):
```bash
python <plugin-path>/skills/bib-and-data-sync/scripts/score_tex.py <abstract.tex> --abstract --max-words <limit>
```
Check the Tier-1 abstract gates:
* Word count within `--max-words`
* Total inline numbers `<= 4` (target 1–3 load-bearing numbers) and `<= 2` per
  sentence (flags number dumping immediately)
* Distinct acronyms `<= 5` (flags jargon overload)
* `0` banned LLM clichés, hedge stacks, or participial tails
* Citations in abstract flagged if venue forbids them

### 3. Evaluate or Draft Using the 5-Beat Backbone Arc
* **In Audit Mode (Read-Only):**
  1. Dispatch `narrative-editor` *(read-only)* to evaluate:
     * **5-Beat Completeness:** Are Context, Gap, Approach/Mechanism, Decisive
       Evidence, and Broader Significance all unmistakably present?
     * **Altitude Check (Too Detailed vs. Too Vague):** Tag every sentence or
       clause that gets bogged down in micro-methods, routine controls,
       condition-by-condition numbers, or niche jargon (`[CUT FROM ABSTRACT]`),
       and verify the 1–3 headline numbers actually sharpen the main story.
     * **One-Pass Clarity:** Can a scientist outside the immediate sub-field
       grasp the core discovery and novelty in a single 45-second read?
  2. Dispatch `rigor-auditor` *(read-only)* against the main manuscript
     chapters / Figure-Walk Spine to verify **grounding**: every claim and
     headline number in the abstract must trace to the main text with matching
     epistemic strength (no overclaiming in the abstract beyond what Results
     establish).
  3. Never edit `.tex` files in Audit Mode; return a prioritized `P0/P1/P2`
     report plus an optional tightened candidate rewrite for author approval.
* **In Draft / Rewrite Mode:**
  1. First extract the manuscript's **Figure-Walk Spine** (via `score_tex.py`
     on the main chapters or by reading `storyline.md` / main chapters) so the
     abstract mirrors the actual visual & narrative backbone—never inventing
     facts or numbers.
  2. Present the compact **5-Beat Backbone Blueprint** (5 bullets showing the
     1–3 key numbers selected and what details were deliberately left out).
  3. Dispatch `science-drafter` (followed by `de-ai-editor` if needed) to write
     one cohesive, flowing paragraph (or structured dissertation abstract if
     required) within the word budget.
  4. Re-run `score_tex.py --abstract` to verify 0 clichés, word-count compliance,
     low acronym clutter, and `<= 4` inline numbers (max `<= 2` per sentence).
