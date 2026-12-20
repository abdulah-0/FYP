# CUI FoE – Final Year Project Report Template (LaTeX / Overleaf)

Faculty of Engineering, COMSATS University Islamabad – Department of Computer Engineering
Implements the report format of the *FYP Evaluation Framework, Version 2 (2025)*.

## Quick start (Overleaf)
1. Overleaf → New Project → Upload Project → select this ZIP.
2. Menu → Compiler: **pdfLaTeX**; Main document: `main.tex`.
3. Edit the *PROJECT DETAILS* block at the top of `main.tex` (title, students, supervisor, examiners, date).
4. Write in `chapters/` and `appendices/`; add references to `references.bib`.
5. Final copy: change line 1 of the document class to `\documentclass[final]{cuifyp}` to hide the yellow guidance boxes.

## Structure (follows the Framework's sample report)
Cover page → Declaration → Inner title page → Final Approval → Dedication → Acknowledgements →
Table of Contents → List of Acronyms → List of Figures → List of Tables → Abstract →
1 Introduction → 2 Literature Review → 3 Modeling and Simulation →
4 Hardware Implementation, Testing and Results → 5 Discussion → 6 Future Work →
Appendices A–C → Bibliography (IEEE).
Front matter uses Roman numerals, main matter Arabic. Lists of acronyms/figures/tables appear in the Table of Contents.

## Formatting rules enforced
Body 12 pt Times (Times New Roman equivalent), justified, 1.5 line spacing, A4, 3.5 cm binding margin,
chapter-wise numbering of figures/tables/equations, IEEE references.

## Rubric self-check (written-report rubric WR1–WR3 and project rubrics)
| Rubric | Where it is addressed |
|---|---|
| R1 Problem identification | Sec. 1.2 |
| R2 Project analysis | Sec. 1.3, Ch. 2 (Tables 2.1, 2.2) |
| R3 Design and development (SDG 9) | Ch. 3, Table 3.1 traceability |
| R4 Investigation | Ch. 4 |
| R5 Knowledge beyond coursework | Sec. 5.7 |
| R6 Modern tool usage | Sec. 3 and 5.6 |
| R7 Engineer and the world (SDG 3/11) | Sec. 1.9, 5.4 |
| R8 Ethical practice (SDG 12) | Sec. 5.5 |
| R9 Individual and teamwork | Sec. 5.8 (contribution table) |
| R10 Project management | Sec. 5.8, Appendix A |
| WR1–WR3 | Class file formatting, numbered figures/tables/equations, `references.bib` |

## Files
`main.tex` project details and document order · `cuifyp.cls` all formatting · `frontmatter/` · `chapters/` ·
`appendices/` · `references.bib` · `figures/cui_logo.jpg` (replace with a higher-resolution logo if available).
