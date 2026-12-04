import importlib.util
import json
from datetime import datetime
from pathlib import Path
import unittest
from unittest.mock import patch
from io import StringIO
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_file_location('prices', Path(__file__).resolve().parents[1] / 'research/tracking/code/update_challenge_prices.py')
prices = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prices)


class AccountingTests(unittest.TestCase):
    def setUp(self):
        self.positions = {'reference_date': '2026-10-16', 'cash_usd': 10, 'capital_usd': 1010, 'positions': {'ETF': {'shares': 10, 'price': 100}}}
        self.history = {'ETF': {'closes': {'2026-10-16': 99, '2026-10-19': 101, '2026-10-20': 100}, 'dividends': {'2026-10-16': 5, '2026-10-20': 1}, 'splits': []}}

    def test_opening_anchor_and_dividend_no_reinvestment(self):
        rows = prices.calculate(self.positions, self.history)
        self.assertEqual([r[1] for r in rows], ['1010.00', '1020.00', '1020.00'])
        self.assertEqual(rows, prices.calculate(self.positions, self.history))

    def test_split_requires_reconciliation(self):
        self.history['ETF']['splits'] = [{'numerator': 2, 'denominator': 1}]
        with self.assertRaises(ValueError):
            prices.calculate(self.positions, self.history)

    def test_issuer_event_is_credited_on_ex_date_once(self):
        ledger = [{'ticker': 'ETF', 'ex_date': '2026-10-20', 'pay_date': '2026-10-22', 'amount': 1}]
        missing = {**self.history['ETF'], 'dividends': {}}
        corrected = prices.apply_verified_distributions('ETF', missing, ledger)
        repeated = prices.apply_verified_distributions('ETF', corrected, ledger)
        self.assertEqual(corrected, repeated)
        self.assertEqual(missing['dividends'], {})
        self.assertEqual([r[1] for r in prices.calculate(self.positions, {'ETF': repeated})],
                         ['1010.00', '1020.00', '1020.00'])

    def test_conflicting_vendor_event_is_rejected(self):
        ledger = [{'ticker': 'ETF', 'ex_date': '2026-10-20', 'amount': 2}]
        with self.assertRaisesRegex(ValueError, 'conflict'):
            prices.apply_verified_distributions('ETF', self.history['ETF'], ledger)

    def test_vendor_rounding_preserves_documented_dividend_precision(self):
        for ticker, exact, rounded in [('STIP', .292917, .293), ('VGSH', .1889, .189),
                                       ('BIL', .30849, .308), ('TIP', .161241, .161)]:
            with self.subTest(ticker=ticker):
                history = {'closes': {}, 'dividends': {'2026-11-02': rounded}, 'splits': []}
                ledger = [{'ticker': ticker, 'ex_date': '2026-11-02', 'amount': exact}]
                corrected = prices.apply_verified_distributions(ticker, history, ledger)
                self.assertEqual(corrected['dividends']['2026-11-02'], exact)
                self.assertEqual(prices.apply_verified_distributions(ticker, corrected, ledger), corrected)
                self.assertEqual(history['dividends']['2026-11-02'], rounded)

    def test_small_non_rounding_discrepancy_is_still_rejected(self):
        ledger = [{'ticker': 'STIP', 'ex_date': '2026-11-02', 'amount': .292917}]
        for vendor in [.2928, .294, 0, float('nan')]:
            with self.subTest(vendor=vendor), self.assertRaisesRegex(ValueError, 'conflict'):
                prices.apply_verified_distributions('STIP', {'dividends': {'2026-11-02': vendor}}, ledger)

    def test_close_precision_matches_notebook(self):
        self.history['ETF']['closes']['2026-10-19'] = 100.999998
        self.assertEqual(prices.calculate(self.positions, self.history)[1][1], '1020.00')

    def test_missing_price_does_not_make_partial_portfolio(self):
        self.positions['positions']['OTHER'] = {'shares': 0, 'price': 100}
        self.history['OTHER'] = {'closes': {'2026-10-16': 100}, 'dividends': {}, 'splits': []}
        with self.assertRaises(ValueError):
            prices.calculate(self.positions, self.history)


class ContributionTests(unittest.TestCase):
    def test_dividends_and_daily_denominator(self):
        tickers = ['SPY','EEMV','DBC','VGSH','SCHD','STIP']
        positions = {'reference_date':'2026-10-16','cash_usd':10,'capital_usd':610,
                     'positions':{t:{'shares':1,'price':100} for t in tickers}}
        histories = {t:{'closes':{'2026-10-16':100,'2026-10-19':110,'2026-10-20':108,'2026-10-21':109},
                        'dividends':{'2026-10-20':2},'splits':[]} for t in tickers}
        rows = prices.calculate(positions,histories)
        result = prices.contributions(positions,histories,rows)['rows']
        self.assertEqual(sum(result[0]['since'].values()),0)
        self.assertAlmostEqual(sum(result[1]['since'].values()),60/610*100)
        self.assertEqual(sum(result[2]['daily'].values()),0)
        self.assertAlmostEqual(sum(result[3]['daily'].values()),6/670*100)
        for i, row in enumerate(result):
            self.assertAlmostEqual(sum(row['since'].values()),(row['nav_usd']/610-1)*100)
            previous=result[max(0,i-1)]['nav_usd']
            self.assertAlmostEqual(sum(row['daily'].values()),(row['nav_usd']/previous-1)*100)

    def test_private_or_unexpected_holdings_are_rejected(self):
        with self.assertRaises(ValueError):
            prices.contributions({'positions':{'OTHER':{}}},{},[])


class FrozenNovemberBookTests(unittest.TestCase):
    def test_missing_vendor_distributions_reconcile_to_checkpoint_nav(self):
        root = Path(__file__).resolve().parents[1]
        positions = json.loads((root / 'research/tracking/opening-positions.json').read_text())
        ledger = json.loads((root / 'research/tracking/verified-distributions.json').read_text())
        histories = {}
        for ticker in positions['positions']:
            raw = json.loads((root / f'research/round-2/data/prices/{ticker}.json').read_text())['chart']['result'][0]
            closes = {datetime.fromtimestamp(stamp, ZoneInfo('America/New_York')).date().isoformat(): close
                      for stamp, close in zip(raw['timestamp'], raw['indicators']['quote'][0]['close'])
                      if datetime.fromtimestamp(stamp, ZoneInfo('America/New_York')).date().isoformat()
                      in ['2026-10-16', '2026-11-02', '2026-11-06']}
            histories[ticker] = prices.apply_verified_distributions(
                ticker, {'closes': closes, 'dividends': {}, 'splits': []}, ledger)
        rows = prices.calculate(positions, histories)
        self.assertEqual(rows[-1][1], '97115068.58')
        contributions = prices.contributions(positions, histories, rows)
        self.assertEqual(contributions['rows'][-1]['nav_usd'], 97115068.58)


class RebalanceTests(unittest.TestCase):
    def setUp(self):
        self.opening = dict(reference_date='2026-10-16', capital_usd=1000, cash_usd=0,
                            positions={'ETF': dict(shares=10, price=100)})
        self.rebalance = dict(reference_date='2026-11-06', capital_usd=1110, cash_usd=10,
                              positions={'ETF': dict(shares=5, price=110), 'STOCK': dict(shares=11, price=50)})
        self.histories = {
            'ETF': dict(closes={'2026-10-16':100,'2026-11-06':110,'2026-11-09':111},
                        dividends={'2026-11-06':1,'2026-11-09':2}, splits=[]),
            'STOCK': dict(closes={'2026-11-06':50,'2026-11-09':51},dividends={},splits=[])}

    def test_rebalance_preserves_history_and_uses_entitled_quantities(self):
        rows, attribution, boundaries = prices.calculate_timeline([self.opening,self.rebalance],self.histories)
        self.assertEqual([r[1] for r in rows],['1000.00','1110.00','1136.00'])
        self.assertEqual(boundaries[0]['difference_usd'],0)
        final=attribution['rows'][-1]
        self.assertAlmostEqual(final['since']['ETF'],12.5)
        self.assertAlmostEqual(final['since']['STOCK'],1.1)
        self.assertAlmostEqual(sum(final['daily'].values()),26/1110*100)
        self.assertEqual(attribution['rows'][1]['since']['STOCK'],0)

    def test_unexplained_own_rebalance_jump_fails(self):
        self.rebalance['cash_usd']+=100
        self.rebalance['capital_usd']+=100
        with self.assertRaisesRegex(ValueError,'NAV jump'):
            prices.calculate_timeline([self.opening,self.rebalance],self.histories)

    def test_peer_round_returns_link_without_artificial_gain(self):
        self.rebalance['cash_usd']+=100
        self.rebalance['capital_usd']+=100
        rows, _, boundaries=prices.calculate_timeline([self.opening,self.rebalance],self.histories,link_rounds=True)
        self.assertAlmostEqual(float(rows[-1][1]),1110*(1236/1210),places=2)
        self.assertEqual(boundaries[0]['difference_usd'],100)

    def test_missing_rebalance_close_fails(self):
        del self.histories['STOCK']['closes']['2026-11-06']
        with self.assertRaisesRegex(ValueError,'snapshot price'):
            prices.calculate_timeline([self.opening,self.rebalance],self.histories)

    def test_third_round_keeps_earned_dividends_and_changes_future_entitlements(self):
        self.histories['ETF']['closes'].update({'2026-11-27':108, '2026-11-30':109})
        self.histories['STOCK']['closes'].update({'2026-11-27':49, '2026-11-30':48})
        self.histories['STOCK']['dividends'].update({'2026-11-27':1, '2026-11-30':2})
        self.histories['NEW'] = dict(closes={'2026-11-27':31, '2026-11-30':32},
                                    dividends={'2026-11-30':.5}, splits=[])
        third = dict(reference_date='2026-11-27', capital_usd=1110, cash_usd=1,
                     receivables_usd=11, positions={'ETF':dict(shares=4,price=108),
                     'STOCK':dict(shares=6,price=49), 'NEW':dict(shares=12,price=31)})
        rows, attribution, boundaries = prices.calculate_timeline(
            [self.opening,self.rebalance,third],self.histories)
        self.assertEqual([row[1] for row in rows],['1000.00','1110.00','1136.00','1110.00','1138.00'])
        self.assertEqual(len(boundaries),2)
        self.assertEqual(attribution['rebalance_dates'],['2026-11-06','2026-11-27'])
        self.assertAlmostEqual(sum(attribution['rows'][-1]['daily'].values()),28/1110*100)
        self.assertAlmostEqual(sum(attribution['rows'][-1]['since'].values()),13.8)
        self.assertEqual(attribution['rows'][-2]['since']['NEW'],0)

    def test_pre_purchase_split_uses_the_new_snapshot_price(self):
        stamp=int(datetime(2026,11,2,9,30,tzinfo=prices.NY).timestamp())
        self.histories['STOCK']['splits']=[{'date':stamp,'numerator':8,'denominator':1}]
        rows,_,_=prices.calculate_timeline([self.opening,self.rebalance],self.histories)
        self.assertEqual(rows[-1][1],'1136.00')

    def test_split_while_held_still_requires_reconciliation(self):
        stamp=int(datetime(2026,11,9,9,30,tzinfo=prices.NY).timestamp())
        self.histories['STOCK']['splits']=[{'date':stamp,'numerator':8,'denominator':1}]
        with self.assertRaisesRegex(ValueError,'split detected'):
            prices.calculate_timeline([self.opening,self.rebalance],self.histories)

    def test_negative_or_invalid_receivable_is_rejected(self):
        for amount in [-1,float('nan')]:
            self.rebalance['receivables_usd']=amount
            with self.subTest(amount=amount),self.assertRaisesRegex(ValueError,'receivables'):
                prices.calculate_timeline([self.opening,self.rebalance],self.histories)

    def test_round3_snapshot_matches_every_submitted_quantity(self):
        import csv
        root=Path(__file__).resolve().parents[1]
        snapshot=json.loads((root/'research/tracking/round3-positions.json').read_text())
        with (root/'research/round-3/results/submission/selected_positions.csv').open() as f:
            expected={r['ticker']:(int(r['target_shares']),float(r['price']))
                      for r in csv.DictReader(f) if int(r['target_shares'])>0}
        self.assertEqual(set(snapshot['positions']),set(expected))
        for ticker,(shares,price) in expected.items():
            self.assertEqual(snapshot['positions'][ticker],{'shares':shares,'price':price})
        self.assertEqual(snapshot['cash_usd'],18.30)
        self.assertEqual(snapshot['receivables_usd'],68008.92)
        balance=prices.non_security_balance(snapshot)
        self.assertAlmostEqual(balance+sum(s*p for s,p in expected.values()),snapshot['capital_usd'],places=2)

    def test_published_contributions_and_peer_line_match_nav(self):
        import csv
        root=Path(__file__).resolve().parents[1]
        rows=list(csv.DictReader((root/'dist/data/challenge-valuations.csv').read_text().splitlines()))
        attribution=json.loads((root/'dist/data/portfolio-contributions.json').read_text())['rows']
        peers=json.loads((root/'dist/data/peer-valuations.json').read_text())
        own=next(s for s in peers['series'] if s['id']=='meridian')
        peer_values=dict(zip(peers['dates'],own['values']))
        self.assertEqual(len(rows),len(attribution))
        for i,(row,entry) in enumerate(zip(rows,attribution)):
            nav=float(row['nav_usd']); previous=float(rows[max(0,i-1)]['nav_usd'])
            self.assertEqual(entry['date'],row['date'])
            self.assertAlmostEqual(sum(entry['since'].values()),(nav/1e8-1)*100,places=7)
            self.assertAlmostEqual(sum(entry['daily'].values()),(nav/previous-1)*100,places=7)
            if row['date'] in peer_values:
                self.assertAlmostEqual(peer_values[row['date']],nav/1e6,places=7)


class CompletedSessionTests(unittest.TestCase):
    def test_history_starts_at_each_stocks_first_holding(self):
        snapshots = [
            {'reference_date': '2026-11-27', 'positions': {'SPY': {}, 'SNDK': {}}},
            {'reference_date': '2026-10-16', 'positions': {'SPY': {}}},
        ]
        starts = prices.holding_start_dates(snapshots)
        with patch.object(prices, 'fetch_history', return_value={}) as fetch:
            prices.fetch_histories(['SPY', 'SNDK'], '2026-10-16', None, starts)
        self.assertCountEqual(fetch.call_args_list, [
            unittest.mock.call('SPY', '2026-10-16', None, None, None),
            unittest.mock.call('SNDK', '2026-11-27', None, None, None),
        ])

    def test_invalid_pre_purchase_close_does_not_block_later_holdings(self):
        stamps = [int(datetime(2026, 11, day, 16, tzinfo=prices.NY).timestamp()) for day in [20, 27, 30]]
        result = {'meta': {'currency': 'USD'}, 'timestamp': stamps,
                  'indicators': {'quote': [{'close': [None, 85.36, 86.0]}]}}
        now = datetime(2026, 12, 2, 4, tzinfo=prices.NY)
        payload = json.dumps({'chart': {'result': [result]}})
        with patch.object(prices.urllib.request, 'urlopen', return_value=StringIO(payload)):
            history = prices.fetch_history('SNDK', '2026-11-27', now)
        self.assertEqual(history['closes'], {'2026-11-27': 85.36, '2026-11-30': 86.0})

        result['indicators']['quote'][0]['close'][2] = None
        payload = json.dumps({'chart': {'result': [result]}})
        with patch.object(prices.urllib.request, 'urlopen', return_value=StringIO(payload)):
            with self.assertRaisesRegex(ValueError, 'invalid close on 2026-11-30'):
                prices.parse_history('SNDK', '2026-11-27', now, result)

    def test_regular_and_early_close_buffer(self):
        for hour in [13,16]:
            end=datetime(2026,11,30,hour,0,tzinfo=prices.NY)
            meta={'currentTradingPeriod':{'regular':{'end':int(end.timestamp())}}}
            self.assertFalse(prices.completed_session(end+prices.timedelta(minutes=29),meta))
            self.assertTrue(prices.completed_session(end+prices.timedelta(minutes=30),meta))

    def test_missing_metadata_keeps_the_later_fallback(self):
        self.assertFalse(prices.completed_session(datetime(2026,11,30,17,0,tzinfo=prices.NY),{}))
        self.assertTrue(prices.completed_session(datetime(2026,11,30,18,0,tzinfo=prices.NY),{}))


class FreshPriceResponseTests(unittest.TestCase):
    def response(self, price):
        stamp = int(datetime(2026, 11, 27, 16, tzinfo=prices.NY).timestamp())
        result = {'meta': {'currency': 'USD'}, 'timestamp': [stamp],
                  'indicators': {'quote': [{'close': [price]}]}}
        return StringIO(json.dumps({'chart': {'result': [result]}}))

    def test_wrong_price_basis_retries_then_accepts_matching_response(self):
        references = [('2026-11-27', 85.36)]
        with patch.object(prices.urllib.request, 'urlopen', side_effect=[
                self.response(682.88), self.response(85.3600006)]) as download, \
                patch.object(prices.time, 'sleep'):
            history = prices.fetch_history('SNDK', '2026-11-27',
                datetime(2026, 12, 2, 13, tzinfo=prices.NY), references)
        self.assertEqual(download.call_count, 2)
        requests = [call.args[0] for call in download.call_args_list]
        self.assertIn('query1.finance.yahoo.com', requests[0].full_url)
        self.assertIn('query2.finance.yahoo.com', requests[1].full_url)
        self.assertNotEqual(requests[0].full_url, requests[1].full_url)
        from urllib.parse import parse_qs, urlsplit
        first_start = int(parse_qs(urlsplit(requests[0].full_url).query)['period1'][0])
        second_start = int(parse_qs(urlsplit(requests[1].full_url).query)['period1'][0])
        self.assertEqual(datetime.fromtimestamp(first_start, prices.NY).date().isoformat(), '2026-11-20')
        self.assertEqual(datetime.fromtimestamp(second_start, prices.NY).date().isoformat(), '2026-11-13')
        self.assertEqual(requests[0].get_header('Cache-control'), 'no-cache')
        self.assertEqual(references, [('2026-11-27', 85.36)])
        self.assertEqual(history['closes']['2026-11-27'], 85.3600006)

    def test_persistent_mismatch_still_rejects_all_responses(self):
        with patch.object(prices.urllib.request, 'urlopen', side_effect=[
                self.response(682.88) for _ in range(3)]) as download, \
                patch.object(prices.time, 'sleep'):
            with self.assertRaisesRegex(ValueError, r'snapshot price 85.36.*682.88'):
                prices.fetch_history('SNDK', '2026-11-27',
                    datetime(2026, 12, 2, 13, tzinfo=prices.NY), [('2026-11-27', 85.36)])
        self.assertEqual(download.call_count, 3)

    def test_all_rebalance_prices_are_validated(self):
        snapshots = [dict(reference_date='2026-10-16', positions={'SPY': {'price': 700}}),
                     dict(reference_date='2026-11-27', positions={'SPY': {'price': 728.32}})]
        self.assertEqual(prices.holding_reference_prices(snapshots),
                         {'SPY': [('2026-10-16', 700), ('2026-11-27', 728.32)]})


class ValidatedHistoryTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 3, 4, tzinfo=prices.NY)
        self.cache = {'closes': {'2026-11-27': 85.36, '2026-11-30': 89.83, '2026-12-01': 93.87},
                      'dividends': {}, 'splits': []}

    def chart(self, days, values):
        return {'meta': {'currency': 'USD'},
                'timestamp': [int(datetime.fromisoformat(d).replace(hour=16,tzinfo=prices.NY).timestamp()) for d in days],
                'indicators': {'quote': [{'close': values}]}}

    def test_missing_older_entry_bar_uses_validated_close_and_new_day_is_fresh(self):
        raw = self.chart(['2026-11-30', '2026-12-01', '2026-12-02'], [None, 93.87, 95.00])
        result = prices.parse_history('SNDK', '2026-11-27', self.now, raw, self.cache)
        self.assertEqual(result['closes'], {**self.cache['closes'], '2026-12-02': 95.0})

    def test_missing_new_day_is_not_filled_from_the_previous_price(self):
        raw = self.chart(['2026-12-02'], [None])
        with self.assertRaisesRegex(ValueError, 'invalid close on 2026-12-02'):
            prices.parse_history('SNDK', '2026-11-27', self.now, raw, self.cache)

    def test_conflicting_valid_price_is_not_silently_replaced(self):
        raw = self.chart(['2026-11-27'], [682.88])
        with self.assertRaisesRegex(ValueError, 'conflicts with validated close'):
            prices.parse_history('SNDK', '2026-11-27', self.now, raw, self.cache)

    def test_invalid_saved_price_is_rejected(self):
        self.cache['closes']['2026-11-27'] = float('nan')
        with self.assertRaisesRegex(ValueError, 'invalid saved close'):
            prices.parse_history('SNDK', '2026-11-27', self.now, self.chart([], []), self.cache)
