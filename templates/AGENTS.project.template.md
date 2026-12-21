# Project Writing Adapter (`AGENTS.md`)

Copy this file to the root of your manuscript repository as `AGENTS.md` and customize the fields below. The `scientific-writing` plugin reads this file first to stay repo-agnostic.

## Manuscript Metadata
* **Project type:** *(e.g., Journal article — Nature / PNAS / JACS / bioRxiv, or PhD thesis)*
* **Entrypoint `.tex`:** `main.tex`
* **Compiler & Bibliography:** *(e.g., LuaLaTeX + Biber / pdfLaTeX + BibTeX / latexmk)*
* **Bibliography file(s):** `references.bib`
* **Citation command(s):** *(e.g., `\autocite{}`, `\parencite{}`, `\textcite{}`, `\citep{}`, `\citet{}`, or `\cite{}`)*

## Directory & Evidence Map
* **Main manuscript files:** *(e.g., `chapters/*.tex` or `sections/*.tex`)*
* **Supplementary / Appendix destination:** *(e.g., `chapters/appendixA.tex` or `supplement.tex` — where minor controls, robustness checks, and exhaustive tables should be triaged)*
* **Raw data / results directory:** *(e.g., `./results/`, `../analysis/outputs/`, or `[TBD]`)*
* **Figures directory:** `figures/`
* **Author voice exemplar (optional):** *(e.g., `.agents/voice-exemplar.md`)*

## Protected Macros & Notation Conventions
* **Protected commands (never alter unless requested):** *(e.g., `\qty{}`, `\unit{}`, `\ce{}`, custom macros in `macros.tex`)*
* **Key domain notation / symbols:** *(list canonical symbols & abbreviations so `rigor-auditor` catches drift)*
* **Venue / formatting constraints:** *(e.g., word limits, figure caps, SI placement rules)*
