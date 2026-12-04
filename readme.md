# Meridian Capital

Asset Management Challenge 2026 at USI. This repository contains the research, final deliverables and website for the team's academic portfolio simulation.

## Research

- [Round 1](research/round-1/readme.md): strategic allocation, optimization and backtesting.
- [Round 2](research/round-2/readme.md): stock valuations, selection and tactical allocation.
- [Round 3](research/round-3/readme.md): performance review, quantitative and macro strategies, and final portfolio risk.
- [Tracking](research/tracking/README.md): confirmed holdings and daily website valuations.

Each round keeps saved inputs, notebooks, results and final deliverables in its own folder. Clone the full repository so the notebooks can access their data. On this Mac, use the existing `base` conda environment and each round's README for execution instructions.

## Reports and presentations

Each round's `submission/latex/` folder contains `main.tex` for the report and `presentation.tex` for the slides, with shared fonts and assets. All use **XeLaTeX and DM Sans**. From the relevant `latex/` folder:

```sh
latexmk -xelatex -outdir=build main.tex
latexmk -xelatex -outdir=build presentation.tex
```

Round 2 also contains `portfolio_description.tex`. In Overleaf, upload the whole source folder, choose the main document and select XeLaTeX. VS Code's workspace settings select the same compiler. Generated files go to the ignored `build/` folder; saved PDFs remain in `submission/`.

## Website

The site is plain HTML, CSS and JavaScript in `dist/`. GitHub Pages publishes that directory when changes reach `main`. Preview locally from the repository root:

```sh
node preview.mjs
```

Open http://127.0.0.1:4173. The three research pages are `round-1.html`, `round-2.html` and `round-3.html`. Published documents live in `dist/materials/`; keep them identical to the corresponding submission PDFs. Use relative links for local assets.

The price-update workflow uses `research/tracking/code/`. Its methodology and manual update commands are in the [tracking guide](research/tracking/README.md). Historical backtests remain separate from the live challenge tracker.
