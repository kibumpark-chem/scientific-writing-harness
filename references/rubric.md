# Scientific Writing Quality Rubric & Convergence Protocol

Canonical scoring reference shared by `rigor-auditor`, `narrative-editor`, `de-ai-editor`, `bib-and-data-sync`, and `manuscript-pipeline`.

---

## Tier 1: Deterministic Gate (`score_tex.py`)

Run before and after prose edits. Zero LLM subjectivity.

| Check | Pass Condition | Severity |
| :--- | :--- | :--- |
| Citation resolution (`\cite*` vs. `*.bib`) | 0 missing keys | **P0 Blocker** |
| Cross-reference resolution (`\ref`/`\eqref`/`\cref` vs. `\label`) | 0 unresolved labels | **P0 Blocker** |
| Unresolved `\todo{[VERIFY: ...]}` tags | 0 at submission (allowed during early draft, always listed) | **P1 (P0 at final)** |
| Banned LLM clichés, throat-clearing, hedge stacks, participial tails | 0 matches | **P1 Important** |
| Decorative citation clusters (`≥ 4` keys in one `\cite*` command) | Flagged for claim-specificity check | **P2 Warning** |
| Number-density clutter (`≥ 4` raw numbers in one main-text sentence or `> 6` per 100 words in prose) | Flagged for Main-vs-SI triage | **P2 Warning** |
| Figure-Walk integrity (`\begin{figure}` audit) | 0 uncited figures (`P1`); sequential first-citation order, `<= 6` panels per main figure, and bold `\textbf{}` caption title (`P2`) | **P1 / P2** |
| Abstract altitude & budget (`--abstract`) | Within word cap (`--max-words`, default 250; 350 for dissertations), `<= 4` total inline numbers (`<= 2` per sentence), `<= 5` distinct acronyms, 0 banned clichés | **P1 / P2** |
| Sentence rhythm & voice alignment | ≥ 30% sentences < 15 words (or within ±20% of author `--fingerprint`) | **P2 Warning** |
| Macro preservation diff (`--diff-check`) | 0 unintended drops/mutations of `\cite*`, `\ref`, `\label`, `\qty`, `\unit`, `\ce` | **P0 Blocker** |
| LaTeX `.log` / `.blg` check (when build logs exist) | 0 undefined citations, 0 undefined references | **P0 Blocker** |

---

## Tier 2: Weighted 5-Dimension Rubric (0–5 Anchored Scale)

Auditors score each target section on **0–5** per dimension.

### Anchor Scale
* **5 (Publication-ready):** Exemplary clarity, grounding, and economy; ready for a top-tier journal or thesis committee.
* **4 (Strong):** Solid science and story; only minor polish or wording tweaks remain.
* **3 (Acceptable with revision):** Core idea intact, but noticeable gaps in evidence triage, cohesion, or rigor require targeted revision.
* **2 (Weak):** Structural confusion, number dumping, unclear novelty, or unsupported claims; needs rework before style polish.
* **1 (Severe flaws):** Major ungrounded claims, broken logic, or pervasive synthetic prose.
* **0 (Unacceptable / Vetoed):** Fabricated citations/metrics or severe causal overclaiming without evidence.

### Weighted Dimensions & Ownership

| # | Dimension | Weight | Primary Owner | What 5 / 5 Means | Hard Veto (Auto-Fail) |
| :-: | :--- | :-: | :--- | :--- | :--- |
| **1** | **Factual Grounding & Traceability** | **25%** | `rigor-auditor` + `bib-and-data-sync` | Every main *and* SI claim, number, and citation traces to verified local data or `.bib`; zero fabrication; zero decorative citation dumps. | **Auto-FAIL** on any invented citation/metric or silent mismatch with data. |
| **2** | **Backbone Story, Figure-Panel Spine, Main-vs-SI Triage & Novelty** | **25%** | `narrative-editor` | Unmistakable conceptual spine; **passes the Figure-Walk Test** (walking Main figure panels & bold titles in sequence tells the full story cleanly); main text shows only load-bearing evidence (zero number dumping or figure narration); minor controls/panels cleanly routed to SI/Appendix with brief pointers; scientific novelty clearly foregrounded without hype. | Score `< 3` blocks style polish and triggers structural/figure/triage revision. |
| **3** | **Epistemic Rigor & Calibration** | **20%** | `rigor-auditor` | Verb strength matches evidence; controls, sample sizes, uncertainty, and boundary conditions stated (concisely in main or detailed in SI/Appendix). | **Auto-FAIL** on causal overclaim without control/proof, or hiding a fatal limitation. |
| **4** | **Cohesion, Precision & Notation** | **15%** | Both auditors | Assertion-first topic sentences; Given -> New sentence flow; exact units/conditions on headline metrics; consistent symbols/terminology and scientific verb tense. | Undefined symbol or conflicting units/numbers across paragraphs. |
| **5** | **Readability, Flow & Author Voice** | **15%** | `narrative-editor` + `de-ai-editor` | Effortless main-text readability, active domain verbs, varied rhythm, zero LLM clichés, aligned with author voice & intellectual punch. | Edits must **never** lower Dimensions 1–3 (no dropped caveats or diluted novelty). |

**Weighted Score Formula:**
`Total = 0.25*D1 + 0.25*D2 + 0.20*D3 + 0.15*D4 + 0.15*D5` (max `5.00`).

---

## Section-Aware Evaluation Profiles

Adjust Dimension 2 & Dimension 3 expectations by manuscript section:

* **Abstract (5-Beat High-Altitude Profile):** *Broad Context (1–2 sentences) -> Specific Knowledge Gap (1 sentence) -> Core Approach & Mechanistic Advance (1–2 sentences) -> Decisive Headline Evidence (at most 1–3 load-bearing key numbers; never dump condition-by-condition stats or micro-methods) -> Novelty & Broader Significance (1–2 sentences)*. Must stay self-contained, accessible to readers outside the immediate sub-specialty (minimal acronyms), faithful to Results without overclaiming, and within target word limits (~150–250 words for journals; ≤ 350 words for dissertations).
* **Introduction:** Crisp funnel (*Established Context -> Specific Tension/Gap -> Why Prior Approaches Fall Short -> Concrete Objective/Approach -> Preview of Core Advance*). Present tense for established facts; avoid dumping Results prematurely.
* **Methods / Theory:** Reproducibility-first (*software versions, force fields/hyperparameters, statistical tests, sample sizes, convergence criteria*). Passive voice is acceptable here; precision overrides brevity. Move exhaustive derivations/parameter tables to Appendix/SI if they break flow.
* **Results:** *Claim/Question -> Decisive Quantitative Evidence (1–2 headline numbers + uncertainty, anchored to sequential Main figure panels) -> Physical/Biological Interpretation -> Concise Pointer to Controls in SI/Appendix*. Minimal speculation; never narrate figure panels bar-by-bar.
* **Main Figures & Captions (Figure-Walk Profile):** Following Main `Fig. 1A -> 1B -> ... -> Fig. N` + bold caption titles alone reconstructs the entire backbone story without reading body text. Each main figure has a bold declarative takeaway title (not a generic label), logical panel flow (typically 2–5 story-advancing panels; control/diagnostic panels moved to SI figures), self-contained experimental/statistical metadata (conditions, sample size $n$, error-bar definitions), and sequential 1-to-1 alignment with prose citations.
* **Discussion / Conclusion:** *Core Mechanistic Takeaway & Novelty Contrast -> Synthesis with Prior Literature -> Explicit Boundary Conditions & Limitations -> Broader Implications / Next Questions*. Do not simply repeat Results numbers.

---

## Tier 3: Closed-Loop Convergence & Anti-Regression Rules

1. **Pass / Accept Criteria:**
   * Tier 1 deterministic checks: **0 P0 blockers** and **0 banned clichés**.
   * Tier 2 weighted rubric: **0 vetoes**, weighted total **>= 4.20 / 5.00**, and **no single dimension < 3**.
2. **Severity Precedence:** Always resolve `P0 Blocker` (grounding/overclaim/broken ref) before `P1 Important` (backbone/triage/novelty/clichés) before `P2 Polish` (cadence/micro-wording).
3. **Anti-Oscillation Order:**
   `Storyboard -> Draft -> Parallel Audit (Rigor + Narrative + Bib/Data) -> Structural/Rigor Patch -> De-AI Style Polish -> Final Regression Gate (score_tex.py --diff-check + brief caveat/novelty check)`.
4. **Hard Iteration Cap:** Maximum **2 revision cycles**. If a `P0` blocker remains because source data, controls, or citations do not exist in the workspace, **STOP** and escalate to the human author with exact `\todo{[VERIFY: ...]}` markers—never loop endlessly or fabricate.
