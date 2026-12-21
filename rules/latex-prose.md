---
trigger: glob
globs: "**/*.tex"
---

# LaTeX Prose, Anti-AI Style & Narrative Clarity Rules

Apply these rules whenever drafting, revising, or polishing `.tex` manuscript prose (skip for non-prose code files).

## 1. Banned LLM Clichés & Synthetic Phrasing
Avoid the following words and constructions unless strictly required as a technical statistical/domain term:
* **Banned words:** *delve, underscore, pivotal, tapestry, realm, landscape, testament, intricate, nuanced, multifaceted, comprehensive, holistic, streamline, leverage, utilize, facilitate, foster, robust* (except statistical/physical robustness), *cutting-edge, state-of-the-art* (unless quantitatively benchmarked against named baselines), *groundbreaking, revolutionary, paradigm-shifting*.
* **Banned phrases & throat-clearing:** *pave the way, shed light on, play a crucial role, it is worth noting, it is important to note, it should be noted, interestingly, importantly, notably, in summary, taken together* (avoid overusing as a crutch).
* **Banned transition crutches:** Do not open consecutive sentences or paragraphs with *Moreover,*, *Furthermore,*, *Additionally,*, or *In addition,*. Let logical Given -> New progression carry the transition.
* **No hedge stacking:** Replace double hedges (*"may potentially suggest"*, *"could possibly indicate"*) with one calibrated verb (*"suggests"*).

## 2. Sentence, Paragraph & Narrative Discipline
* **Assertion-first paragraphs:** Open every paragraph directly with the mechanism, finding, or conceptual claim—no throat-clearing preamble.
* **Given -> New flow:** Start sentences with known/given context from the previous sentence and place the new finding or physical takeaway in the **stress position** (end of the sentence).
* **Active domain verbs:** Replace nominalizations (*"performed an analysis of"*, *"exhibited a reduction in"*) with concrete verbs (*"analyzed"*, *"decreased"*). Passive voice is acceptable in Methods when standard for procedure clarity, but prefer active voice in Introduction, Results, and Discussion.
* **Natural sentence rhythm:** Vary sentence length deliberately so at least ~30% of sentences are concise (< 15 words), or match the project's measured author voice fingerprint if available. Break up monotonous 25–35 word multi-clause chains.
* **Cut synthetic syntax patterns:** Avoid repetitive triadic lists (*"X, Y, and Z"* in back-to-back sentences) and participial tail clauses (*"..., thereby enabling X"*, *"..., thus highlighting Y"*).

## 3. Anti-Number-Dumping in Main Text
* Do not pack 4+ raw numbers into a single prose sentence when summarizing a multi-condition result. State the physical/scientific contrast in prose with 1–2 headline numbers (including uncertainty/units) and point to the corresponding figure, table, or Supplementary/Appendix section for full breakdowns.
* Interpret figures instead of narrating them (*"Chaperone binding lowered the folding barrier by 2.4 kcal/mol (Fig. 3B)"*, not *"In Fig. 3B, the blue bar is 5.1, the red bar is 2.7, and the gray bar is 4.9"*).
