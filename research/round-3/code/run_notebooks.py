"""Run the Round 3 submission notebooks with a fresh Python kernel for each."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import os
import sys
import time

import nbformat
from nbclient import NotebookClient


NOTEBOOKS = [
    '01_round2_review.ipynb',
    '02_quant_strategy.ipynb',
    '03_macro_strategy.ipynb',
    '04_portfolio_and_risk.ipynb',
]


def run(root, notebooks):
    with TemporaryDirectory(prefix='meridian-kernels-') as temporary:
        temporary = Path(temporary)
        kernel = temporary / 'kernels/python3'
        kernel.mkdir(parents=True)
        (kernel / 'kernel.json').write_text(json.dumps({
            'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
            'display_name': 'Python 3', 'language': 'python',
        }))
        os.environ['JUPYTER_PATH'] = str(temporary)
        environment = dict(os.environ)
        environment.update({
            'MPLCONFIGDIR': str(temporary / 'matplotlib'),
            'IPYTHONDIR': str(temporary / 'ipython'),
            'JUPYTER_RUNTIME_DIR': str(temporary / 'runtime'),
            'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1',
            'VECLIB_MAXIMUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1',
        })
        os.environ.update(environment)
        for name in notebooks:
            path = root / 'code' / name
            notebook = nbformat.read(path, as_version=4)
            for cell in notebook.cells:
                if cell.cell_type == 'code':
                    cell.outputs = []
                    cell.execution_count = None
            started = time.monotonic()
            client = NotebookClient(notebook, timeout=600, kernel_name='python3')
            client.execute(cwd=str(root / 'code'), env=environment)
            nbformat.write(notebook, path)
            cells = sum(cell.cell_type == 'code' for cell in notebook.cells)
            print(f'{name}: {cells} code cells completed in {time.monotonic() - started:.1f}s', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebooks', nargs='*')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    arguments = parser.parse_args()
    unknown = set(arguments.notebooks) - set(NOTEBOOKS)
    if unknown:
        parser.error('Unknown notebooks: ' + ', '.join(sorted(unknown)))
    run(arguments.root.resolve(), arguments.notebooks or NOTEBOOKS)
