"""Sort the events by Unix time, keep running sums, and subtract the sums at consecutive midnights."""
from bisect import bisect_left
from calendar import timegm
from datetime import date, timedelta
from itertools import accumulate
from time import strptime


def _seconds(at):
    seconds, zone = timegm(strptime(at[:19], "%Y-%m-%dT%H:%M:%S")), at[19:]
    if zone != "Z":
        ahead = 3600 * int(zone[1:3]) + 60 * int(zone[4:])
        seconds += ahead if zone[0] == "-" else -ahead
    return seconds


def solve(data):
    events = sorted((_seconds(event["at"]), event["value"]) for event in data["events"])
    times = [time for time, _ in events]
    sums = [0, *accumulate(value for _, value in events)]
    first, last = (timegm(strptime(data[name], "%Y-%m-%d")) for name in ("first_day", "last_day"))
    before = [sums[bisect_left(times, midnight)] for midnight in range(first, last + 86400 + 1, 86400)]
    start = date.fromisoformat(data["first_day"])
    return [
        [str(start + timedelta(days=n)), after - until]
        for n, (until, after) in enumerate(zip(before, before[1:]))
    ]
