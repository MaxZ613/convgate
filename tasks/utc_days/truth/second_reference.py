"""A second reference and check, written from spec.md alone. Shares no code or method with check.py: no date library."""


def _number(year, month, day):
    """Days since 0000-03-01 in the Gregorian calendar. Years are counted from March, so a leap day comes last."""
    if month < 3:
        year, month = year - 1, month + 12
    return 365 * year + year // 4 - year // 100 + year // 400 + (153 * (month - 3) + 2) // 5 + day - 1


def _name(number):
    """The date with this number: the year, then the month, whose first day is the last one not after it."""
    year = number // 365
    while _number(year, 3, 1) > number:
        year -= 1
    month = 14
    while _number(year + month // 13, (month - 1) % 12 + 1, 1) > number:
        month -= 1
    year, month = year + month // 13, (month - 1) % 12 + 1
    return f"{year:04}-{month:02}-{number - _number(year, month, 1) + 1:02}"


def _day(text):
    return _number(int(text[0:4]), int(text[5:7]), int(text[8:10]))


def _utc_day(at):
    """The number of the UTC day: all seconds since day 0, less the offset, floor-divided into days."""
    seconds = _day(at) * 86400 + int(at[11:13]) * 3600 + int(at[14:16]) * 60 + int(at[17:19])
    if at[19] != "Z":
        offset = int(at[20:22]) * 3600 + int(at[23:25]) * 60
        seconds += offset if at[19] == "-" else -offset
    return seconds // 86400


def reference(data):
    placed = [(_utc_day(event["at"]), event["value"]) for event in data["events"]]
    return [
        [_name(number), sum(value for day, value in placed if day == number)]
        for number in range(_day(data["first_day"]), _day(data["last_day"]) + 1)
    ]


def check(data, output):
    """Why `output` is wrong, or None. Takes the events' values away from the output, which must leave zeros only."""
    first, last = _day(data["first_day"]), _day(data["last_day"])
    if not isinstance(output, list):
        return "not a list"
    left = {}
    for pair in output:
        if not isinstance(pair, list) or len(pair) != 2:
            return "not a pair"
        day, total = pair
        if not isinstance(day, str) or not isinstance(total, int) or isinstance(total, bool):
            return "wrong types"
        if day != _name(first + len(left)):
            return f"{day!r} is not the next day"
        left[first + len(left)] = total
    if len(left) != last - first + 1:
        return "wrong number of days"
    for event in data["events"]:
        number = _utc_day(event["at"])
        if first <= number <= last:
            left[number] -= event["value"]
    wrong = [number for number, rest in left.items() if rest]
    return f"wrong total on {_name(wrong[0])}" if wrong else None
