# Round 3: momentum, profitability and a small macro allocation

Prices: **27 November 2026**. Trade date: **28 November**. Holdings are frozen through **27 December**.

We allocate 12% of NAV to the 26-stock Bloomberg momentum/profitability screen, 5% to SHY and 3% to GLD. Kroger and Hormel keep their quantities, Adobe is about 3.5%, and we retain about half of HPQ. BMY and Exxon are closed. All six current SAA ETF quantities are reduced proportionally before whole-share rounding. The original SAA remains the benchmark.

| Allocation | Final quantity or NAV weight |
|---|---:|
| Six core ETFs | 58.77% combined |
| Kroger | 116,215 shares |
| Hormel | 305,167 shares |
| Adobe | 14,382 shares |
| HPQ | 63,763 shares |
| 26 quant companies | 12% combined |
| SHY | 59,104 shares; about 5% |
| GLD | 8,655 shares; about 3% |

The book contains **30 company stocks and eight ETFs**. Economic NAV is **$96,482,817.11**: Bloomberg principal of **$96,414,808.19** plus **$68,008.92** of earned dividend receivables. Cash is **$18.30**, with zero fees.

## Notebooks

Read them in this order. Each also runs independently from saved inputs.

| Notebook | What it calculates |
|---|---|
| [1. Round 2 review](code/01_round2_review.ipynb) | NAV, dividends, return, volatility, Sharpe, position attribution and the six stock decisions; earlier valuation sensitivities |
| [2. Quant strategy](code/02_quant_strategy.ipynb) | The exact Bloomberg FORM rule, current passing list and all eleven EQBT exports; signal and sample-period comparisons, alpha, IR, VaR and Sharpe haircuts |
| [3. Macro strategy](code/03_macro_strategy.ipynb) | Overheating diagnosis, CFNAI cross-check, SHY/GLD sizing, monthly exposure history, full-portfolio macro alternatives and dated failure conditions |
| [4. Portfolio and risk](code/04_portfolio_and_risk.ipynb) | Risk-based capital choice, proportional core funding, quantities, joint TE, daily checks, covariance alternatives, frozen holding periods, uncertainty and stress scenarios |

The [saved inputs](data/submission/readme.md) include the eleven Bloomberg backtests and refreshed values. The [result tables](results/submission/readme.md) are written by the notebooks. The shared calculations are in [round3.py](code/round3.py).

## Run the analysis

The tested environment is Python 3.13 in the existing `base` conda environment. Package versions are in [requirements.txt](requirements.txt). From the repository root:

```sh
conda activate base
python research/round-3/code/run_notebooks.py
```

The runner opens a fresh kernel for each notebook, executes all cells and saves the outputs in the notebook. It also writes the result tables. It uses the active environment's Python and makes no permanent changes to the kernel configuration. No live market-data connection is needed.

After a run, `python research/round-3/code/check_submission.py` compares the quantities, notebook results, workbook and report.

To rerun one notebook:

```sh
python research/round-3/code/run_notebooks.py 03_macro_strategy.ipynb
```

## Submission files

- [Final report](submission/AMC3_Report.pdf).
- [Report LaTeX](submission/latex/main.tex) and [logo](submission/latex/Meridian-Capital-Official-Logo.png), matching the shared Overleaf report.
- [Final Excel model](results/submission/Meridian_Round3_Model.xlsx).
- [Full holdings](results/submission/selected_positions.csv), [trade list](results/submission/trades.csv) and [Bloomberg targets](results/submission/bloomberg_positions.csv).

The report has ten content pages plus its cover and contents. Both class checkpoint assignments and the portfolio description are included in it. The [presentation](submission/AMC3_Presentation.pdf) has 14 main slides, an unnumbered thank-you page and five backup slides. Its [editable source and speaking prompts](submission/presentation/readme.md) match the 1 December Overleaf revision.

Build the report from the saved source:

```sh
python scripts/build_documents.py round-3-report round-3-presentation
```

This writes `build/documents/round-3-report.pdf`. The report uses pdfLaTeX and Lato. All diagrams are contained in the LaTeX source; the adjacent logo is its only image dependency. [Document instructions](../documents.md) cover the earlier rounds too. The report records the submitted inputs; changing an assumption requires reviewing both the notebook results and report text.

## What the evidence supports

Monthly annual TE is **3.78%**, cash-distribution daily-63 TE **5.14%**, daily-252 TE **4.89%**, and the conditional short-history estimate **6.08%**. The written limit is 7%; our additional 6.5% guard is a research choice. Estimated annual volatility is 9.55%, against SAA's 7.89%.

The main frozen test uses nineteen sessions, with cash distributions kept as cash. The portfolio has higher Sharpe than SAA in **181 of 327 overlapping windows** and **11 of 18** in the first non-overlapping sequence. Every starting offset and other holding lengths are shown. The uncertainty intervals include zero. The long frozen control has Sharpe **1.455 versus SAA 1.943**; the standalone MQ rule has **0.461 versus Russell 0.647**.

We tried eleven Bloomberg variants, 1,290 targeted weight cases and 331,479 broader grid rows during the research. Those cases share data and overlap. The final notebooks show the construction of the implemented book and the relevant comparisons. Repeated testing, current-stock selection and short histories prevent a claim of independent validation or a dependable future Sharpe improvement.

Earlier [Round 1](../round-1/readme.md) and [Round 2](../round-2/readme.md) notebooks remain in their original folders.
