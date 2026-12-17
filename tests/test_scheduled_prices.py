import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research/tracking/code'))
import scheduled_prices as scheduled

prices = scheduled.prices
RETRY = '37 0,3,8,11,14 * * 2-6'


class ScheduledPricesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.object(prices, 'ROOT', root))
        self.data = root / 'dist/data'
        self.data.mkdir(parents=True)
        self.summary = root / 'summary'
        self.enterContext(patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(self.summary)))
        self.enterContext(patch('sys.stdout', new_callable=io.StringIO))
        self.now = datetime(2026, 12, 17, 3, 37, tzinfo=prices.NY)
        self.publish('2026-12-15', '2026-12-15')

    def publish(self, meridian, peers):
        (self.data / 'challenge-valuations.csv').write_text(f'date,nav_usd\n{meridian},100\n')
        (self.data / 'peer-valuations.json').write_text(json.dumps({'dates': [peers]}))

    def test_blank_quote_recovers_then_checks_stop(self):
        stamp = int(datetime(2026, 12, 16, 16, tzinfo=prices.NY).timestamp())
        quotes = {'close': [None]}
        chart = {'meta': {'currency': 'USD'}, 'timestamp': [stamp],
                 'indicators': {'quote': [quotes]}}

        def fetch():
            prices.parse_history('ADBE', '2026-12-15', self.now, chart)

        with patch.object(prices, 'main', side_effect=fetch) as download:
            self.assertFalse(scheduled.refresh(scheduled.PRIMARY, self.now))
            self.assertIn('ADBE', self.summary.read_text())
            self.assertFalse(scheduled.both_current('2026-12-16'))
            quotes['close'] = [100]
            self.assertTrue(scheduled.refresh(RETRY, self.now))
            self.publish('2026-12-16', '2026-12-16')
            self.assertFalse(scheduled.refresh(RETRY, self.now))
            self.assertEqual(download.call_count, 2)

    def test_peer_lag_keeps_catch_up_active(self):
        self.publish('2026-12-16', '2026-12-15')
        with patch.object(prices, 'main') as download:
            self.assertTrue(scheduled.refresh(RETRY, self.now))
            download.assert_called_once()

    def test_final_and_manual_runs_surface_missing_price(self):
        with patch.object(prices, 'main', side_effect=prices.MissingClose('ADBE')):
            for schedule in (scheduled.FINAL_RETRY, '', None):
                with self.subTest(schedule=schedule), self.assertRaises(prices.MissingClose):
                    scheduled.refresh(schedule, self.now)

    def test_validation_error_is_never_deferred(self):
        with patch.object(prices, 'main', side_effect=ValueError('conflicting close')):
            with self.assertRaisesRegex(ValueError, 'conflicting close'):
                scheduled.refresh(RETRY, self.now)

    def test_target_follows_new_york_close_and_weekends(self):
        for timestamp, day in [('2026-12-17T00:37+00:00', '2026-12-16'),
                               ('2026-12-19T17:37+00:00', '2026-12-18'),
                               ('2026-12-21T20:00+00:00', '2026-12-18'),
                               ('2026-07-13T20:37+00:00', '2026-07-13')]:
            with self.subTest(timestamp=timestamp):
                self.assertEqual(scheduled.latest_weekday(datetime.fromisoformat(timestamp)), day)
