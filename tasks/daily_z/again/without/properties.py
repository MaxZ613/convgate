"""Properties of daily_z. Kinds: 1 a fact about the output, 2 a conserved total, 3 the known effect of a change."""
import json
from datetime import date, datetime, timedelta, timezone
from math import inf, sqrt

OFFSETS = [0, 60, 120, 330, 345, 570, 765, 840, 840, -30, -60, -210, -300, -570, -720, -720]
LOW, HIGH = date(2000, 1, 3), date(2099, 12, 28)  # days on which every offset gives an allowed local date
DAY = timedelta(days=1)


def check(data, output):
    # Kind 1. "A list with one entry per calendar day from first_day to last_day, both included. Each entry is a number or null."
    if type(output) is not list or len(output) != len(_days(data)):
        return "not a list with one entry per day"
    if any(z is not None and (type(z) not in (int, float) or not -inf < z < inf) for z in output):
        return "an entry is neither null nor a number"
    # Kind 1, a bound. A day with a score has an event, and at least 2 other days with events come before it.
    if sum(z is not None for z in output) > max(0, len(data["events"]) - 2):
        return "more scores than the events allow"
    return None


def changes(data, rng):
    made = [_rewritten(data, rng), _apart(data, rng, False), _apart(data, rng, True), _nulled(data, rng)]
    return [change for change in made if change]


def compare(name, data, output, changed, changed_output):
    kind, _, details = name.partition(" ")
    details = json.loads(details)

    if kind == "rewritten":
        # Kind 3, a scale and a shift. Without effect: the order of events, the offset a UTC time is written with, one event
        # split into two with the same sum, moving all dates by the same number of days, events on days that are neither
        # listed nor in a baseline. Adding the same amount to the total of every day that has events changes neither
        # total - mean nor the deviation. Multiplying every value by f multiplies total - mean by f and the deviation by |f|.
        sign = details["sign"]
        for i, (z, new) in enumerate(zip(output, changed_output)):
            if not _same(z if z is None else sign * z, new):
                return f"entry {i} was {z}, and is {new} after a rewriting that may only multiply it by {sign}"
        return None

    if kind == "nulled":
        # Kind 3, an effect the spec states directly. "The entry is null if d has no events, if its baseline has fewer than 2
        # totals, or if all totals in its baseline are equal": the change brings this about for these days.
        for i in details["null"]:
            if changed_output[i] is not None:
                return f"entry {i} is not null after the change that makes it null"
        # Kind 3, no effect. An entry depends only on its day and the `lookback` days before it.
        for i, (z, new) in enumerate(zip(output, changed_output)):
            if not any(i - data["lookback"] <= j <= i for j in details["touched"]) and not _same(z, new):
                return f"entry {i} went from {z} to {new}, though nothing changed on its day or in its baseline"
        return None

    step = changed["lookback"] + 1
    scores = [changed_output[n * step] for n in range(len(details["copies"]))]
    for (i, added), new in zip(details["copies"], scores):
        z = output[i]
        if kind == "alone" and added == 0 and not _same(z, new):
            # Kind 3, no effect. An entry depends only on its day and the `lookback` days before it. Days with no events are
            # left out of the baseline, so a longer lookback that only adds such days has no effect. Nor has moving the dates.
            return f"entry {i} was {z}, and is {new} with only its own day and baseline kept"
        if kind == "doubled":
            # Kind 3. Every total of the baseline occurs twice as often: same mean, twice the sum of squares, and n - 1
            # becomes 2n - 1. So null stays null, and the score grows by a factor sqrt((2n - 1) / (2n - 2)), where n is
            # somewhere from 2 to `lookback`.
            if (z is None) != (new is None):
                return f"entry {i} went from {z} to {new} when its baseline was doubled"
            if z is not None:
                least, most = sorted((z * sqrt(1 + 1 / (2 * data["lookback"] - 2)), z * sqrt(1.5)))
                if not least - _slack(z, new, least) <= new <= most + _slack(z, new, most):
                    return f"entry {i} went from {z} to {new} when its baseline was doubled, not between {least} and {most}"
    if kind == "alone" and len(scores) >= 3 and details["copies"][1][1]:
        # Kind 3, a shift. The same day and baseline three times, with 0, a and 2a added to the day's total. The baseline does not
        # hold the day itself, so the score rises in two equal steps, or is null all three times.
        a, b, c = scores[:3]
        if None in (a, b, c):
            if not a is b is c:
                return f"adding to a day's total took its score from {a} to {b} and {c}"
        elif abs((c - b) - (b - a)) > 2 * _slack(a, b, c) or c < a - _slack(a, c):
            return f"adding the same amount twice to a day's total took its score from {a} to {b} and {c}"
    return None


def _slack(*scores):
    """Two accepted answers for the same score differ by less than this."""
    return 2.1e-6 * max(1, *map(abs, scores))


def _same(a, b):
    return a is b if a is None or b is None else abs(a - b) <= _slack(a, b)


# Making the changed inputs

def _days(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    return [first + n * DAY for n in range((last - first).days + 1)]


def _by_day(data):
    """{UTC day: [(UTC time, offset in minutes, value)]}"""
    found = {}
    for event in data["events"]:
        local = datetime.fromisoformat(event["at"])
        utc = local.astimezone(timezone.utc).replace(tzinfo=None)
        found.setdefault(utc.date(), []).append((utc, int(local.utcoffset().total_seconds()) // 60, event["value"]))
    return found


def _at(rng, utc, offset=0):
    """This UTC time with another offset, or with `offset` if the others tried don't give an allowed date."""
    for minutes in (*rng.sample(OFFSETS, 4), offset):
        local = utc + timedelta(minutes=minutes)
        if 2000 <= local.year <= 2099:
            break
    zone = f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}" if minutes else "Z"
    return local.isoformat() + zone


def _time(rng, day):
    second = rng.choice([0, 86399, rng.randint(0, 86399)])
    return datetime(day.year, day.month, day.day) + timedelta(seconds=second)


def _input(rng, events, first, last, lookback):
    rng.shuffle(events)
    return {"events": [{"at": at, "value": value} for at, value in events],
            "first_day": first.isoformat(), "last_day": last.isoformat(), "lookback": lookback}


def _rewritten(data, rng):
    days, lookback = _days(data), data["lookback"]
    start, end = days[0] - lookback * DAY, days[-1]
    kept = {day: events for day, events in _by_day(data).items() if start <= day <= end}

    # Move all dates, if they stay where every offset can be used.
    used = [*kept, days[0], days[-1]]
    least, most = max(-400, (LOW - min(used)).days), min(400, (HIGH - max(used)).days)
    move = rng.randint(least, most) * DAY if least <= most else 0 * DAY

    room = 100 - sum(map(len, kept.values()))
    size = rng.choice([1, 2, 2, 3])
    big = sum(size * abs(value) > 100 for events in kept.values() for *_, value in events)
    if big * (size - 1) > room:
        size, big = 1, 0
    room -= big * (size - 1)
    factor = size * rng.choice([-1, -1, 1])

    # An amount for every day, as one more event a day. Often it brings the total of one day to 0.
    amount = 0
    if kept and len(kept) <= room:
        room -= len(kept)
        amount = rng.choice([-1, 1]) * rng.randint(1, 40)
        single = -factor * sum(value for *_, value in rng.choice(list(kept.values())))
        if 0 < abs(single) <= 100 and rng.random() < 0.6:
            amount = single

    events = []
    for day, old in kept.items():
        new = []
        for utc, offset, value in old:
            at = _at(rng, utc + move, offset)
            if size * abs(value) > 100:
                new += [(at, value * factor // size)] * size
            elif value * factor % 2 == 0 and room > 0 and rng.random() < 0.3:
                new += [(at, value * factor // 2)] * 2
                room -= 1
            else:
                new.append((at, value * factor))
        if amount:
            new.append((rng.choice(new)[0], amount))
        events += new

    # Events that no entry depends on.
    for day in (start + move - DAY, end + move + DAY, start + move - rng.randint(2, 5) * DAY):
        if room > 0 and LOW <= day <= HIGH:
            events.append((_at(rng, _time(rng, day)), rng.randint(-100, 100)))
            room -= 1
    details = json.dumps({"sign": 1 if factor > 0 else -1})
    return f"rewritten {details}", _input(rng, events, days[0] + move, days[-1] + move, lookback)


def _targets(days, lookback, filled, rng, few):
    """Places of days in the range, those with an event and at least 2 earlier days with events in reach first."""
    def rank(i):
        near = sum(days[i] - back * DAY in filled for back in range(1, lookback + 1))
        ends = (days[i] - lookback * DAY in filled) + (days[i] - (lookback + 1) * DAY in filled)
        return (days[i] in filled and near >= 2, (near <= 3 if few else ends + (near < lookback)) + 2 * rng.random())

    return sorted(range(len(days)), key=rank, reverse=True)


def _apart(data, rng, doubled):
    """Some days, each with its own baseline and nothing else, one after the other and out of each other's reach."""
    days, lookback, filled = _days(data), data["lookback"], _by_day(data)
    if doubled and lookback > 30:
        return None
    longer = 2 * lookback if doubled else min(60, lookback + rng.randint(1, 4))
    targets = _targets(days, lookback, filled, rng, doubled)
    wanted = [(i, 0) for i in targets[:8]]
    amount = rng.randint(1, 50)
    if not doubled and days[targets[0]] in filled:
        wanted[1:1] = [(targets[0], amount), (targets[0], 2 * amount)]

    copies, events = [], []
    base = min(max(days[targets[0]] + rng.randint(-300, 300) * DAY, date(2000, 6, 1)), date(2099, 6, 1))
    for i, added in wanted:
        target = base + len(copies) * (longer + 1) * DAY
        if (target - base).days + 1 > 100:
            break
        new = []
        for back in range(lookback + 1):
            for utc, _, value in filled.get(days[i] - back * DAY, []):
                moved = utc + (target - days[i])
                new.append((_at(rng, moved), value))
                if doubled and back:
                    new.append((_at(rng, moved - lookback * DAY), value))
        if added:
            new.append((_at(rng, _time(rng, target)), added))
        if len(events) + len(new) > 100:
            break
        copies.append((i, added))
        events += new
        last = target
    if not copies:
        return None
    return f"{'doubled' if doubled else 'alone'} {json.dumps({'copies': copies})}", _input(rng, events, base, last, longer)


def _nulled(data, rng):
    """Leaves one day with a baseline of equal totals or of one total, and another day with no events."""
    days, lookback, filled = _days(data), data["lookback"], _by_day(data)
    targets = _targets(days, lookback, filled, rng, False)
    chosen, null, touched = targets[0], [targets[0]], set()
    window = [day for back in range(1, lookback + 1) if (day := days[chosen] - back * DAY) in filled]
    value = rng.choice([-1, 1]) * rng.randint(1, 100)
    keep = rng.choice(window) if window and rng.random() < 0.35 else None
    for day in window:
        touched.add(day)
        if keep is None:
            filled[day] = [(*rng.choice(filled[day])[:2], value)]
        elif day != keep:
            del filled[day]
    others = [i for i in targets if i != chosen and days[i] in filled and days[i] not in window]
    if others:
        null.append(others[0])
        touched.add(days[others[0]])
        del filled[days[others[0]]]
    if not touched:
        return None
    events = [(_at(rng, utc, offset), v) for old in filled.values() for utc, offset, v in old]
    details = {"null": null, "touched": sorted((day - days[0]).days for day in touched)}
    return f"nulled {json.dumps(details)}", _input(rng, events, days[0], days[-1], lookback)
