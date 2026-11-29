"""Compare the executed notebooks, holdings, Excel model and saved report."""
from pathlib import Path
import argparse
import re
import subprocess

import nbformat
import numpy as np
import openpyxl
import pandas as pd

import round3
from run_notebooks import NOTEBOOKS


def check(root):
    data = round3.load(root)
    positions = pd.read_csv(data.output / 'selected_positions.csv', index_col='ticker')
    rebuilt, budget = round3.allocate(data, extra_hpq=125)
    np.testing.assert_array_equal(positions.target_shares, rebuilt.target_shares)
    np.testing.assert_allclose(positions.target_weight, rebuilt.target_weight, atol=1e-12)
    expected = {'KR': 116215, 'HRL': 305167, 'ADBE': 14382, 'HPQ': 63763,
                'SPY': 20520, 'EEMV': 80171, 'DBC': 494355, 'SCHD': 53956,
                'VGSH': 49995, 'STIP': 167101, 'SHY': 59104, 'GLD': 8655,
                'BMY': 0, 'XOM': 0}
    for ticker, shares in expected.items():
        assert positions.at[ticker, 'target_shares'] == shares, ticker
    assert (positions.target_shares >= 0).all()
    assert positions.target_shares.gt(0).sum() == 38
    assert budget['company_stocks'] == 30
    assert round(budget['cash'], 2) == 18.30
    np.testing.assert_allclose(positions.target_market_value.sum() + budget['cash'] + budget['receivables'],
                               budget['NAV'], atol=.0001, rtol=0)
    assert positions.identifier.eq(positions.index + ' US Equity').all()
    assert positions.currency.eq('USD').all()
    assert positions.price_date.eq('2026-11-27').all()
    assert positions.trade_date.eq('2026-11-28').all()

    model = openpyxl.load_workbook(data.output / 'Meridian_Round3_Model.xlsx', data_only=True)
    assert model.sheetnames == ['Decision', 'Holdings', 'Windows', 'Risk', 'Signals', 'Returns', 'EQBT']
    found = set()
    for row in model['Holdings'].iter_rows(values_only=True):
        if row[0] in positions.index:
            ticker = row[0]
            assert row[4] == positions.at[ticker, 'target_shares'], ticker
            assert row[5] == positions.at[ticker, 'trade_shares'], ticker
            found.add(ticker)
    assert found == set(positions.index)
    for sheet in model:
        for row in sheet:
            assert all(cell.data_type != 'e' for cell in row), sheet.title

    windows = pd.read_csv(data.output / 'frozen_windows.csv')
    primary = windows[windows.case.eq(round3.PRIMARY) & windows.horizon.eq('19 sessions')]
    assert len(primary) == 327
    assert primary.Sharpe_difference.gt(0).sum() == 181
    nonoverlapping_sequence = primary[primary.nonoverlapping]
    assert len(nonoverlapping_sequence) == 18 and nonoverlapping_sequence.Sharpe_difference.gt(0).sum() == 11
    for row_number, row in enumerate(primary.itertuples(), start=15):
        for column, field in [('C', 'portfolio_return'), ('D', 'SAA_return'),
                              ('F', 'portfolio_Sharpe'), ('G', 'SAA_Sharpe'), ('I', 'annual_TE')]:
            np.testing.assert_allclose(model['Windows'][f'{column}{row_number}'].value,
                                       getattr(row, field), atol=1e-9, rtol=0)

    source = (root / 'submission/latex/main.tex').read_text()
    report_rows = re.findall(r'& ([A-Z]+) US Equity & ([\d,]+) & (\d+\.\d+) & ([+-]?[\d,]+) & (\d+\.\d+)\\\\', source)
    assert len(report_rows) == 40
    for ticker, shares, weight, trade, price in report_rows:
        row = positions.loc[ticker]
        assert int(shares.replace(',', '')) == row.target_shares, ticker
        assert int(trade.replace(',', '')) == row.trade_shares, ticker
        np.testing.assert_allclose(float(weight), row.target_weight * 100, atol=.000501, rtol=0)
        np.testing.assert_allclose(float(price), row.price, atol=.005, rtol=0)
    text = subprocess.check_output(['pdftotext', '-layout', str(root / 'submission/AMC3_Report.pdf'), '-'], text=True)
    assert len(text.split('\f')[:-1]) == 12
    performance = pd.read_csv(data.output / 'round2_performance.csv', index_col=0)
    assert performance.at['Portfolio', 'Sharpe'].round(2) == -1.48
    assert performance.at['SAA at Round 2 target weights', 'Sharpe'].round(2) == -3.24
    cells = 0
    for name in NOTEBOOKS:
        notebook = nbformat.read(root / 'code' / name, as_version=4)
        for cell in notebook.cells:
            if cell.cell_type == 'code':
                cells += 1
                assert cell.execution_count is not None, name
                assert not any(output.output_type == 'error' for output in cell.outputs), name
                assert '/Users/' not in cell.source and '/private/tmp/' not in cell.source, name
    print(f'Checked {cells} executed cells, all 40 holdings, 327 windows, the Excel model and the 12-page report.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    check(parser.parse_args().root.resolve())
