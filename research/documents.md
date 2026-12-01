# Rebuilding the reports and slides

The repository contains the editable LaTeX, fonts, logos and figures for the saved Round 1 and Round 2 reports and presentations. Their slide sources reflect the 12 November Overleaf versions. Round 3 contains the final report source downloaded on 29 November, including the adjusted quant diagram spacing. Its presentation was synced from Overleaf on 1 December, preserving the team's layout and main slide order.

| Document | Main source | Saved PDF | Pages | Engine |
|---|---|---|---:|---|
| Round 1 report | [main.tex](round-1/submission/latex/main.tex) | [report.pdf](round-1/submission/report.pdf) | 13 | XeLaTeX |
| Round 1 presentation | [main.tex](round-1/submission/presentation/main.tex) | [presentation.pdf](round-1/submission/presentation.pdf) | 16 | XeLaTeX |
| Round 2 report | [main.tex](round-2/submission/latex/main.tex) | [AMC2_Report.pdf](round-2/submission/AMC2_Report.pdf) | 12 | XeLaTeX |
| Round 2 portfolio description | [portfolio_description.tex](round-2/submission/latex/portfolio_description.tex) | [AMC2_Portfolio_Description.pdf](round-2/submission/AMC2_Portfolio_Description.pdf) | 3 | XeLaTeX |
| Round 2 presentation | [main.tex](round-2/submission/presentation/main.tex) | [AMC2_Presentation.pdf](round-2/submission/AMC2_Presentation.pdf) | 17 | XeLaTeX |
| Round 3 report | [main.tex](round-3/submission/latex/main.tex) | [AMC3_Report.pdf](round-3/submission/AMC3_Report.pdf) | 12 | pdfLaTeX |
| Round 3 presentation | [main.tex](round-3/submission/presentation/main.tex) | [AMC3_Presentation.pdf](round-3/submission/AMC3_Presentation.pdf) | 20 | pdfLaTeX |

## Build the documents

Use a TeX installation containing `latexmk`, XeLaTeX and pdfLaTeX, such as MacTeX or TeX Live. The small build helper uses Python's standard library. From the repository root:

```sh
python scripts/build_documents.py
```

This builds all seven documents into `build/documents/`. To build only Round 3:

```sh
python scripts/build_documents.py round-3-report round-3-presentation
```

The helper selects the correct engine, resolves contents and references, and keeps compiler files in a temporary folder. It preserves the saved submission PDFs and website files. No market-data download or notebook execution is needed for the document builds.

Round 3 uses Lato and pdfLaTeX. Its figures are drawn in `main.tex`; the adjacent logo is its only image dependency. Round 1 and Round 2 use the saved DM Sans fonts and require XeLaTeX because their sources use `fontspec`.

## Edit in VS Code

Open the Desktop `meridian-capital` folder and use LaTeX Workshop. For Round 1 and Round 2 choose the `latexmk (xelatex)` recipe. For Round 3 choose a pdfLaTeX recipe. Run **LaTeX Workshop: Build LaTeX project**, then **View LaTeX PDF file**.

Compiler output goes into a Git-ignored `build/` folder. Review a rebuilt document before replacing a saved submission PDF or website copy.

## Edit in Overleaf

Upload the full source folder for the document, including fonts and figures. Set the engine from the table above. For Round 3, upload `main.tex` and `Meridian-Capital-Official-Logo.png` and choose pdfLaTeX.

Shared projects: [Round 1 report](https://www.overleaf.com/project/6acea052fb4be150601f2382), [Round 1 presentation](https://www.overleaf.com/project/6acf74587cbaa56d0ba71183), [Round 2 report](https://www.overleaf.com/project/6ae9ddb29f60dfa97d0803c2), [Round 2 presentation](https://www.overleaf.com/project/6ae9e2672f6ea8c4f0fddc87), [Round 3 report](https://www.overleaf.com/project/6b01a9b0143915e4ba1d2ee1), [Round 3 presentation](https://www.overleaf.com/project/6b01afb9a5a3f1c8adf48679).

## Recalculate the research

The [Round 1](round-1/readme.md) and [Round 2](round-2/readme.md) folders contain their submitted research notebooks and saved data. The [Round 3 notebooks](round-3/readme.md) cover performance, signals, macro and the final portfolio.

```sh
conda activate base
python research/round-3/code/run_notebooks.py
```

Notebook outputs and CSV tables recalculate from saved inputs. The report records the final allocation and dated observations; its inline diagrams do not update automatically when assumptions change. Review the report, model and quantities together after any change. The presentation matches the shared Overleaf version; the report, models and notebooks remain the submitted versions.
