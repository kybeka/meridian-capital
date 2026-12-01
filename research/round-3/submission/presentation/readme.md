# Round 3 presentation

The source and saved PDF match the shared Overleaf presentation updated on 1 December 2026. The main talk has 14 numbered slides, followed by an unnumbered thank-you page and five backup slides (20 PDF pages). The submitted portfolio quantities are unchanged. The opening shows the allocation, slide 8 separates the quant-rule and full-portfolio Sharpe comparisons, and the macro section distinguishes the two stress scenarios. The closing slide explains the weight decisions.

- [Shared Overleaf project](https://www.overleaf.com/project/6b01afb9a5a3f1c8adf48679)
- [Saved presentation PDF](../AMC3_Presentation.pdf)
- [Speaking prompts](speaking_notes.md): a suggested ten-minute pacing guide. The source also contains speaker notes.

Build from the repository root:

```sh
python scripts/build_documents.py round-3-presentation
```

This uses pdfLaTeX, Lato and standard TeX packages. All charts and diagrams are in `main.tex`; the adjacent logo is the only external image. It does not require the earlier draft figures or DM Sans files. The output goes to `build/documents/round-3-presentation.pdf`.
