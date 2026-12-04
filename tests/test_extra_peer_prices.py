import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research/tracking/code'))
from extra_peer_prices import basket_values,estimate_series,close_on

class ForeignPeerTests(unittest.TestCase):
    def history(self,currency,closes,dividends=None,splits=None):
        return dict(currency=currency,closes=closes,dividends=dividends or {},splits=splits or [])
    def test_foreign_stock_includes_both_price_and_currency_return(self):
        book=dict(reference_date='2026-11-06',cash_usd=0,positions={'EU':dict(shares=10,price=100,currency='EUR',fx_rate=1.1)})
        h={'EU':self.history('EUR',{'2026-11-06':100,'2026-11-09':110}),
           'EURUSD=X':self.history('USD',{'2026-11-06':1.1,'2026-11-09':1.2})}
        v=basket_values(book,['2026-11-06','2026-11-09'],h)
        self.assertAlmostEqual(v['2026-11-06'],1100)
        self.assertAlmostEqual(v['2026-11-09'],1320)
    def test_pence_is_converted_before_gbp_to_usd(self):
        b=dict(reference_date='2026-11-06',cash_usd=5,positions={'UK':dict(shares=100,price=200,currency='GBp',fx_rate=1.25)})
        h={'UK':self.history('GBp',{'2026-11-06':200,'2026-11-09':200},{'2026-11-09':10}),
           'GBPUSD=X':self.history('USD',{'2026-11-06':1.25,'2026-11-09':1.25})}
        self.assertAlmostEqual(basket_values(b,['2026-11-06','2026-11-09'],h)['2026-11-09'],267.5)
    def test_local_holiday_carries_last_close_but_rejects_stale_quotes(self):
        h=self.history('USD',{'2026-11-06':50})
        self.assertEqual(close_on(h,'2026-11-09'),50)
        with self.assertRaises(ValueError):close_on(h,'2026-11-12')
    def test_actual_listing_currency_must_match(self):
        b=dict(reference_date='2026-11-06',cash_usd=0,positions={'EU':dict(shares=1,price=1,currency='EUR',fx_rate=1)})
        with self.assertRaises(ValueError):basket_values(b,['2026-11-06'],{'EU':self.history('USD',{'2026-11-06':1})})
    def test_rebalance_is_linked_without_adding_a_nav_jump(self):
        def b(day,ticker,q,p):return dict(reference_date=day,cash_usd=0,positions={ticker:dict(shares=q,price=p,currency='USD',fx_rate=1)})
        team=dict(id='a',name='A',source_url='https://example.com',holdings_verified_on='2026-11-30',holdings_round=2,carry_forward=True,snapshots=[b('2026-11-06','OLD',10,100),b('2026-11-09','NEW',20,200)])
        h={'OLD':self.history('USD',{'2026-11-06':100,'2026-11-09':110}),
           'NEW':self.history('USD',{'2026-11-09':200,'2026-11-10':220})}
        self.assertEqual(estimate_series(team,['2026-11-06','2026-11-09','2026-11-10'],h)['values'],[100,110,121])
    def test_unknown_earlier_path_remains_blank(self):
        b=dict(reference_date='2026-11-06',cash_usd=0,positions={'A':dict(shares=1,price=None,currency='USD',fx_rate=1)})
        team=dict(id='a',name='A',source_url='https://example.com',holdings_verified_on='2026-11-30',holdings_round=2,carry_forward=True,opening_index=99.09,snapshots=[b])
        h={'A':self.history('USD',{'2026-11-06':100,'2026-11-09':110})}
        self.assertEqual(estimate_series(team,['2026-10-16','2026-11-06','2026-11-09'],h)['values'],[None,99.09,108.999])
    def test_split_during_holding_requires_review(self):
        b=dict(reference_date='2026-11-06',cash_usd=0,positions={'A':dict(shares=1,price=1,currency='USD',fx_rate=1)})
        h={'A':self.history('USD',{'2026-11-06':1,'2026-11-09':1},splits=[{'day':'2026-11-09'}])}
        with self.assertRaises(ValueError):basket_values(b,['2026-11-06','2026-11-09'],h)
