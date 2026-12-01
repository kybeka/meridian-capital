"""Build the saved reports and slides without replacing submission PDFs."""

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = {
    'round-1-report': 'research/round-1/submission/latex/main.tex',
    'round-1-presentation': 'research/round-1/submission/presentation/main.tex',
    'round-2-report': 'research/round-2/submission/latex/main.tex',
    'round-2-portfolio-description': 'research/round-2/submission/latex/portfolio_description.tex',
    'round-2-presentation': 'research/round-2/submission/presentation/main.tex',
    'round-3-report': 'research/round-3/submission/latex/main.tex',
    'round-3-presentation': 'research/round-3/submission/presentation/main.tex',
}
ENGINES = {name: ('-pdf', 'pdflatex') for name in ('round-3-report', 'round-3-presentation')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('documents', nargs='*', help='Document names; omit to build all saved documents.')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/documents')
    args = parser.parse_args()
    selected = args.documents or list(DOCUMENTS)
    unknown = set(selected) - DOCUMENTS.keys()
    if unknown:
        parser.error('Unknown documents: ' + ', '.join(sorted(unknown)))
    compilers = {ENGINES.get(name, ('-xelatex', 'xelatex'))[1] for name in selected}
    if not shutil.which('latexmk') or any(not shutil.which(name) for name in compilers):
        parser.error('Install latexmk and the selected TeX engines with MacTeX or TeX Live.')
    destination = args.output.resolve()
    if destination.is_relative_to(ROOT / 'research') or destination.is_relative_to(ROOT / 'dist'):
        parser.error('Choose a build folder outside research/ and dist/ to preserve the saved deliverables.')
    destination.mkdir(parents=True, exist_ok=True)
    for name in selected:
        source = ROOT / DOCUMENTS[name]
        engine = ENGINES.get(name, ('-xelatex', 'xelatex'))[0]
        with TemporaryDirectory(prefix='meridian-latex-') as temporary:
            result = subprocess.run(
                ['latexmk', engine, '-interaction=nonstopmode', '-halt-on-error',
                 '-outdir=' + temporary, source.name],
                cwd=source.parent, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            )
            if result.returncode:
                log = destination / (name + '-build.log')
                log.write_text(result.stdout)
                raise SystemExit(f'Build failed for {name}. See {log}')
            output = destination / (name + '.pdf')
            shutil.copy2(Path(temporary) / (source.stem + '.pdf'), output)
            print(f'Built {output}')


if __name__ == '__main__':
    main()
