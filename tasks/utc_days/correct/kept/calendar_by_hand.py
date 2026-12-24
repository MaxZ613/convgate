"""No date library: subtract the offset from the minute of the day, and step the date by one if that leaves the day."""


def _days_in(year, month):
    if month == 2:
        return 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _next(day):
    year, month, number = day
    if number < _days_in(year, month):
        return year, month, number + 1
    return (year, month + 1, 1) if month < 12 else (year + 1, 1, 1)


def _previous(day):
    year, month, number = day
    if number > 1:
        return year, month, number - 1
    return (year, month - 1, _days_in(year, month - 1)) if month > 1 else (year - 1, 12, 31)


def _parse(text):
    return tuple(int(part) for part in text.split("-"))


def _utc_day(at):
    day, minute, zone = _parse(at[:10]), int(at[11:13]) * 60 + int(at[14:16]), at[19:]
    if zone != "Z":
        minute -= int(zone[0] + "1") * (int(zone[1:3]) * 60 + int(zone[4:6]))
    if minute < 0:
        return _previous(day)
    return _next(day) if minute >= 24 * 60 else day


def solve(data):
    days = [_parse(data["first_day"])]
    while days[-1] != _parse(data["last_day"]):
        days.append(_next(days[-1]))
    place = {day: i for i, day in enumerate(days)}
    totals = [0] * len(days)
    for event in data["events"]:
        i = place.get(_utc_day(event["at"]))
        if i is not None:
            totals[i] += event["value"]
    return [["%04d-%02d-%02d" % day, total] for day, total in zip(days, totals)]
