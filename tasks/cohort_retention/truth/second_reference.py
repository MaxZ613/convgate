"""A second reference and check, written from spec.md alone. Shares no code or method with check.py.

All times are whole seconds from a hand-made calendar. Each user becomes the number of full days observed and the set of
day numbers with a return, and one pass over the users adds them up.
"""
MONTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
DAY = 86400


def _offset(text):
    seconds = int(text[1:3]) * 3600 + int(text[4:6]) * 60
    return -seconds if text[0] == "-" else seconds


def _seconds(text):
    """Seconds from Sunday 2000-12-31 00:00 UTC. Every fourth year is a leap year from 2001 to 2098."""
    year, month, day = int(text[:4]) - 2001, int(text[5:7]), int(text[8:10])
    days = year * 365 + year // 4 + sum(MONTHS[: month - 1]) + (month > 2 and year % 4 == 3) + day
    return days * DAY + int(text[11:13]) * 3600 + int(text[14:16]) * 60 + int(text[17:19]) - _offset(text[19:])


def _name(days):
    """The date `days` days after 2000-12-31."""
    if days == 0:
        return "2000-12-31"
    cycles, left = divmod(days - 1, 1461)
    years = min(left // 365, 3)
    left -= years * 365
    for month, length in enumerate(MONTHS, 1):
        length += month == 2 and years == 3
        if left < length:
            return f"{2001 + cycles * 4 + years}-{month:02}-{left + 1:02}"
        left -= length


def reference(data):
    ends = {user["id"]: _seconds(data["observed_until"]) for user in data["users"]}
    zones = {user["id"]: _offset(user["utc_offset"]) for user in data["users"]}
    timeline = sorted((_seconds(event["at"]), event["user"], event["type"]) for event in data["events"])
    for at, user, kind in reversed(timeline):
        if kind in data["closing_types"]:
            ends[user] = min(ends[user], at)
    starts, active = {}, {}
    for at, user, kind in timeline:
        if kind not in data["activity_types"] or at >= ends[user]:
            continue
        if user in starts:
            active[user].add((at - starts[user]) // DAY)
        else:
            starts[user], active[user] = at, set()
    weeks = {user: (at + zones[user]) // DAY // 7 for user, at in starts.items()}
    if not weeks:
        return []
    first, last = min(weeks.values()), max(weeks.values())
    sizes = [0] * (last - first + 1)
    counts = [[[0, 0] for _ in data["days"]] for _ in sizes]
    for user, week in weeks.items():
        sizes[week - first] += 1
        full_days = (ends[user] - starts[user]) // DAY
        for count, n in zip(counts[week - first], data["days"]):
            if n < full_days:
                count[0] += 1
                count[1] += n in active[user]
    return [
        {"week": _name((first + i) * 7), "users": size,
         "retention": [{"day": n, "observed": seen, "retained": back, "rate": 10000 * back // seen if seen else None}
                       for n, (seen, back) in zip(data["days"], counts[i])]}
        for i, size in enumerate(sizes)
    ]


def _flat(value, path=()):
    """Every leaf of a JSON value with its place and kind, so that two values can be compared as plain lists."""
    if isinstance(value, dict):
        yield path, "object", len(value)
        for name in sorted(value):
            yield from _flat(value[name], (*path, name))
    elif isinstance(value, list):
        yield path, "list", len(value)
        for place, item in enumerate(value):
            yield from _flat(item, (*path, place))
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield path, "number", value
    else:
        yield path, type(value).__name__, value


def check(data, output):
    """Why `output` is wrong, or None."""
    wanted, given = _flat(reference(data)), _flat(output)
    for want in wanted:
        got = next(given, None)
        if got != want:
            return f"wrong at {want[0]}"
    return None if next(given, None) is None else "something extra"
