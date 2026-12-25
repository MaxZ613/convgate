"""Sort the events by epoch day, group them, and cut each baseline out of the sorted days with bisect."""
from bisect import bisect_left
from calendar import timegm
from datetime import datetime
from itertools import groupby
from math import fsum, sqrt
from time import strptime


def solve(data):
    pairs = sorted(
        (int(datetime.strptime(event["at"], "%Y-%m-%dT%H:%M:%S%z").timestamp()) // 86400, event["value"])
        for event in data["events"]
    )
    days, totals = [], []
    for day, group in groupby(pairs, key=lambda pair: pair[0]):
        days.append(day)
        totals.append(sum(value for _, value in group))

    first, last = (timegm(strptime(data[name], "%Y-%m-%d")) // 86400 for name in ("first_day", "last_day"))
    answer = [None] * (last - first + 1)
    for i in range(bisect_left(days, first), bisect_left(days, last + 1)):
        baseline = totals[bisect_left(days, days[i] - data["lookback"]):i]
        if len(baseline) >= 2 and min(baseline) != max(baseline):
            middle = sum(baseline) / len(baseline)
            variance = fsum((total - middle) ** 2 for total in baseline) / (len(baseline) - 1)
            answer[days[i] - first] = (totals[i] - middle) / sqrt(variance)
    return answer
