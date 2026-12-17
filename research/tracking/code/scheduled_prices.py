"""Run the daily valuation or catch up a delayed Yahoo close."""
import csv
import json
import os
from datetime import datetime, timedelta

import update_challenge_prices as prices

PRIMARY = '37 21 * * 1-5'
FINAL_RETRY = '37 17 * * 2-6'


def latest_weekday(now):
    # This is a download hint only. The feed determines actual trading days.
    day = (now.astimezone(prices.NY) - timedelta(hours=16, minutes=30)).date()
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day.isoformat()


def both_current(target):
    data = prices.ROOT / 'dist/data'
    with (data / 'challenge-valuations.csv').open(newline='') as source:
        meridian = list(csv.DictReader(source))[-1]['date']
    peers = json.loads((data / 'peer-valuations.json').read_text())['dates'][-1]
    return min(meridian, peers) >= target


def refresh(schedule, now):
    if schedule and schedule != PRIMARY and both_current(latest_weekday(now)):
        print('Both trackers are current. Skipping the catch-up.')
        return False
    try:
        prices.main()
    except prices.MissingClose as error:
        if not schedule or schedule == FINAL_RETRY:
            raise
        message = f'{error}. Keeping the last verified valuations until the next scheduled check.'
        print(f'::warning::{message}')
        if os.environ.get('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
                print(message, file=summary)
        return False
    return True


if __name__ == '__main__':
    ready = refresh(os.environ.get('PRICE_SCHEDULE'), datetime.now(prices.NY))
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        print(f'ready={str(ready).lower()}', file=output)
