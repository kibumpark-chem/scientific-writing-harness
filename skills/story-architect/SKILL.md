---
name: story-architect
description: >-
  Builds a plain-text storyline.md paragraph contract before drafting or
  restructuring a scientific manuscript section, locking the conceptual
  backbone, scientific novelty contrast, and Main-vs-Supplementary evidence
  triage. Invoke via /story-architect or before drafting a new section from
  notes or data.
---

# Story Architect (`/story-architect`)

Create an explicit, plain-text narrative blueprint **before** writing or
revising `.tex` prose so the main text stays clear, high-impact, and free of
number dumping.

## Procedure
1. **Load project context:** Read the active repository's root `AGENTS.md` (if
   present) to identify the target venue/thesis conventions, bibliography path,
   raw data location, and Supplementary/Appendix destination.
2. **Inspect user inputs:** Read the user's bullet notes, data tables/logs,
   figure list, or existing draft `.tex` section.
3. **Draft the Storyline & Paragraph Contract:** Follow the schema in
   [storyline.template.md](../../templates/storyline.template.md) and produce:
   * **Section Spine:** Core Question, Core Mechanism/Insight, Novelty Contrast
     (explicitly comparing prior work vs. this advance, zero hype words), and a
     One-Sentence Takeaway for a busy reader.
   * **Paragraph Contract Table:** For every planned paragraph, specify:
     1. Assertion / Backbone Claim (the exact topic sentence idea),
     2. Decisive Evidence `[MAIN]` (at most 1–2 headline numbers + figure/table
        reference),
     3. Minor Controls & Sensitivity Checks `[MOVE TO SI/APPENDIX]` (preserving
        full rigor without cluttering main text),
     4. Grounding Source (exact data file or `.bib` key, or `\todo{[VERIFY]}`),
     5. Logical Transition to the next paragraph.
   * **Open Verification Items:** Any missing numbers, controls, or citations
     that need author input before drafting.
4. **Save or present for fast approval:** If the user wants a persistent file
   (recommended for multi-session chapters), write `storyline.md` alongside the
   draft notes (never overwrite existing `.tex` or `.bib` files). Ask the user
   to confirm or tweak the spine before running `/science-drafter`.
