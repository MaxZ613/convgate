"""Wrong: it counts several events with the same `at` only once."""
from datetime import date
from math import sqrt


def utc_ordinal(at):
    """The UTC day of `at` as a day number, by hand."""
    day = date.fromisoformat(at[:10]).toordinal()
    minute = int(at[11:13]) * 60 + int(at[14:16])
    zone = at[19:]
    if zone != "Z":
        shift = int(zone[1:3]) * 60 + int(zone[4:6])
        minute = minute - shift if zone[0] == "+" else minute + shift
    if minute < 0:
        return day - 1
    if minute >= 24 * 60:
        return day + 1
    return day


def solve(data):
    values = {event["at"]: event["value"] for event in data["events"]}
    totals = {}
    for at, value in values.items():
        day = utc_ordinal(at)
        totals[day] = totals.get(day, 0) + value

    first = date.fromisoformat(data["first_day"]).toordinal()
    last = date.fromisoformat(data["last_day"]).toordinal()
    lookback = data["lookback"]
    n = total = squares = 0
    answer = []
    for day in range(first - lookback, last + 1):
        if day >= first:
            spread = n * squares - total * total  # n * (n - 1) times the sample variance
            if day in totals and spread > 0:
                answer.append((n * totals[day] - total) / sqrt(n * spread / (n - 1)))
            else:
                answer.append(None)
        for moved, sign in ((day, 1), (day - lookback, -1)):
            if moved in totals and moved >= first - lookback:
                n += sign
                total += sign * totals[moved]
                squares += sign * totals[moved] ** 2
    return answer
