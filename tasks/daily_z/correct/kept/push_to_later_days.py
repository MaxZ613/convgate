"""Turn it around: each day's total is pushed into the running mean and spread (Welford) of every later day it serves."""
from datetime import date, datetime, timedelta


class Baseline:
    def __init__(self):
        self.n, self.mean, self.spread = 0, 0.0, 0.0

    def push(self, total):
        self.n += 1
        step = total - self.mean
        self.mean += step / self.n
        self.spread += step * (total - self.mean)

    def score(self, total):
        if self.n < 2 or self.spread == 0:
            return None
        return (total - self.mean) / (self.spread / (self.n - 1)) ** 0.5


def solve(data):
    start = date.fromisoformat(data["first_day"])
    length = (date.fromisoformat(data["last_day"]) - start).days + 1
    totals = {}
    for event in data["events"]:
        moment = datetime.fromisoformat(event["at"])
        utc = moment.replace(tzinfo=None) - (moment.utcoffset() or timedelta(0))
        place = (utc.date() - start).days
        totals[place] = totals.get(place, 0) + event["value"]

    baselines = [Baseline() for _ in range(length)]
    for place, total in totals.items():
        for later in range(max(0, place + 1), min(length, place + data["lookback"] + 1)):
            baselines[later].push(total)
    return [baselines[i].score(totals[i]) if i in totals else None for i in range(length)]
