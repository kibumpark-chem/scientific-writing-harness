# Scientific Writing Harness — Global Guardrails

These rules apply across all manuscript writing, auditing, and editing tasks whenever the `scientific-writing` plugin is enabled. Project-specific paths (`.bib` location, raw data folders, venue rules, protected macros) belong in the active repository's root `AGENTS.md`.

## 1. Zero Fabrication & Evidence Traceability
* Never invent `\cite{}` (or `\autocite`, `\parencite`, `\citep`, `\citet`, `\textcite`) keys, metrics, sample sizes, p-values, error bars, software versions, force-field parameters, or experimental conditions.
* Whenever required data or a citation is missing from the user's notes, local result files, or `.bib` database, insert `\todo{[VERIFY: specific missing detail]}` instead of guessing.
* Every quantitative claim in `.tex` files must trace to either a local result/data file (check the active repo's `AGENTS.md` for data paths, or search `./results/` and `../results/`) or an explicit verified entry in the project's `.bib` file(s).
* Never emit decorative citation clusters (e.g., dumping 4+ unverified references at the end of a generic claim). Every cited key must specifically ground the claim it is attached to.

## 2. Narrative Backbone, Figure-First Spine & Main-vs-Supplementary Triage
* **Backbone story first:** Every section must advance one clear conceptual spine (*Question -> Core Mechanism/Insight -> Decisive Evidence -> Why It Matters*). Every paragraph must earn its place on that spine.
* **Figure-Walk principle:** A reader must be able to reconstruct the manuscript's complete main backbone story *solely by following the Main figures and their panels in sequence* (reading panel progression, bold takeaway titles, and captions without reading body paragraphs).
  * Main figures hold only story-advancing, load-bearing panels (typically 2–5 panels per figure). Move routine negative controls, parameter sweeps, secondary ablations, and diagnostic plots to Supplementary Figures / Appendices.
  * Every Main figure caption opens with a **bold declarative takeaway title** (not a dry descriptive label), walks panels in logical order, and stays self-contained (conditions, sample sizes, and error-bar definitions).
  * Cite Main figures and panels in sequential order in the prose, and ensure zero orphan (uncited) figures or panels.
* **No number dumping:** Never prove a claim by reciting tables, figures, or exhaustive test statistics row-by-row in main-text prose. Report only the 1–2 decisive, load-bearing quantities (with uncertainty and comparison scale) that establish the point, immediately explain what they mean scientifically, and point to the corresponding figure panel or table.
* **Main vs. Supplementary/Appendix discipline:** Keep the main text clear, readable, and focused on core discoveries. Route secondary ablations, sensitivity sweeps, routine negative controls, exhaustive pairwise comparisons, and minor robustness checks to Supplementary Information / Appendices, retaining only a concise one-phrase main-text pointer (e.g., *"This trend held across all parameter controls (Appendix A; Table S2)."*). Moving minor tests to SI preserves full rigor without cluttering the main narrative.
* **Abstract altitude & backbone discipline:** An abstract must convey the overall message and backbone story (*Broad Context -> Specific Gap -> Core Approach/Mechanism -> 1–3 Decisive Findings -> Broader Significance*) at high conceptual altitude so any scientist can grasp the takeaway in one pass. Include only the 1–3 load-bearing key numbers (if they sharpen the headline message) and cut granular parameters, exhaustive condition-by-condition numbers, routine controls, and dense acronym strings.

## 3. Epistemic Calibration & Novelty Without Hype
* Match verb strength strictly to evidence: use *demonstrate* or *establish* only for mathematical proofs, causal interventions, or replicated controlled benchmarks; use *indicate*, *suggest*, or *are consistent with* for observational, correlational, or single-condition findings.
* Preserve essential boundary conditions, assumptions, and uncertainty metrics—never drop a load-bearing caveat for brevity.
* **Preserve scientific novelty and innovation:** Explicitly contrast what prior work assumed or could not resolve against the concrete conceptual, mechanistic, or methodological advance here. Ban empty hype adjectives (*groundbreaking, revolutionary, paradigm-shifting, cutting-edge*), but never let epistemic caution or de-AI trimming flatten a genuine innovation into timid prose.

## 4. Scientific Verb Tense & LaTeX Safety
* **Tense consistency:** Use *present tense* for established knowledge and when referring to figures/tables in the current work (*"Fig. 2 shows..."*); use *past tense* for your performed experiments, simulations, and observations (*"We measured..."*).
* **LaTeX safety:** Never modify custom macros, `\label{}`, `\ref{}`, `\eqref{}`, `\cref{}`, `\Cref{}`, `\autoref{}`, `\qty{}`, `\unit{}`, `\ce{}`, or document-class commands unless explicitly requested.
* **Surgical edits:** Propose targeted line diffs or section-scoped edits rather than rewriting entire untouched files. Never alter `.tex` or `.bib` files during read-only audits (`rigor-auditor`, `narrative-editor`).
