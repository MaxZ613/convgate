"""Properties of right answers to spec.md. The kinds 1, 2 and 3 are those of BRIEF.md.

Days are day numbers (date.toordinal) in UTC throughout. The name of a change says which days it is about.
"""
from datetime import date, datetime
from itertools import combinations
from math import isfinite, sqrt

DAY = 24 * 3600
LOW, HIGH = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
OFFSETS = [0, 840, 780, 330, 345, 60, 30, 1, -720, -660, -210, -300, -60, -30, -1]


class NoFit(Exception):
    """This change would not give an allowed input."""


def check(data, output):
    first, last = _range(data)
    # Kind 1, shape and length: "A list with one entry per calendar day from first_day to last_day, both included".
    if type(output) is not list or len(output) != last - first + 1:
        return "not a list with one entry per day"
    # Kind 1, shape: "Each entry is a number or null".
    for i, entry in enumerate(output):
        if entry is not None and (type(entry) not in (int, float) or not isfinite(entry)):
            return f"entry {i} is neither a number nor null"
    # Kind 1, bound: a number needs an event on its own day and two totals on earlier days.
    if sum(entry is not None for entry in output) > max(0, len(data["events"]) - 2):
        return "more numbers than the events allow"
    return None


def changes(data, rng):
    made = []
    for change in (_same, _rearranged, _doubled, _touched, _steps):
        try:
            result = change(data, rng)
        except NoFit:
            continue
        if result:
            made.append(result)
    return made


def compare(name, data, output, changed, changed_output):
    kind, *about = name.split()
    first, last = _range(data)
    new_first, new_last = _range(changed)
    lookback = data["lookback"]
    old = dict(zip(range(first, last + 1), output))
    new = dict(zip(range(new_first, new_last + 1), changed_output))

    if kind == "same":
        # Kind 3, scale, shift, new order and items without effect. Every total t became k * t + c, which leaves
        # (total - mean) / deviation as it is, with its sign turned if k < 0. The rest has no effect: the order of the
        # events, their time within the UTC day, the offset it is written with, an event split into several with the
        # same sum, all dates moved together, and more days in the output.
        moved, sign = int(about[0]), int(about[1])
        for day in old:
            if day + moved in new and not _close(_times(old[day], sign), new[day + moved]):
                return f"entry of {_text(day)} changed from {old[day]} to {new[day + moved]}, sign {sign}"

    elif kind == "rearranged":
        # Kind 3, new order and items without effect: the baseline is "the list of totals of the lookback calendar days
        # just before d", so it does not matter which of these days has which total, and days outside have no effect.
        # Where three totals were mirrored about their own mean, the sum and the sum of squares are conserved, and with
        # them the mean and the deviation.
        day = int(about[0])
        if not _close(old[day], new[day]):
            return f"entry of {_text(day)} changed from {old[day]} to {new[day]}"

    elif kind == "doubled":
        # Kind 3, every day became two days with the same total, and lookback doubled: each baseline holds all its
        # totals twice.
        start, end = int(about[0]), int(about[1])
        days = {_utc(event["at"])[0] for event in data["events"]}
        for day in range(start, end + 1):
            before, after = old[day], new[start + 2 * (day - start)]
            # "null if d has no events, if its baseline has fewer than 2 totals, or if all totals are equal": a number
            # stays a number, and null stays null.
            if (before is None) != (after is None):
                return f"entry of {_text(day)} went from {before} to {after} with every day doubled"
            if before is None:
                continue
            # "with n - 1 in the denominator": the mean stays, the deviation shrinks, so an entry moves away from 0.
            if abs(before) > 1e-3 and not abs(after) > abs(before):
                return f"entry of {_text(day)} did not grow with every day doubled: {before}, {after}"
            # The same rule: twice the squares over 2n - 1 in place of n - 1 scales the entry by a factor of n alone.
            n = sum(day - lookback <= d < day for d in days)
            if n >= 2 and not _close(before * sqrt((2 * n - 1) / (2 * n - 2)), after):
                return f"entry of {_text(day)} went from {before} to {after} with its {n} totals doubled"

    elif kind == "touched":
        # One day's total was raised by a known amount, and all events of a later day were taken away.
        raised, amount, emptied = map(int, about)
        for day in old:
            # Kind 3, items without effect: an event counts only for its own day and the lookback days after it.
            if not any(day - lookback <= d <= day for d in (raised, emptied)) and not _close(old[day], new[day]):
                return f"entry of {_text(day)} changed from {old[day]} to {new[day]} by events it does not depend on"
        # Kind 3: "null if d has no events".
        if emptied and new[emptied] is not None:
            return f"entry of {_text(emptied)} is not null after its events were taken away"
        # Kind 3: "d itself is not one of them", so the baseline stays, and with it whether the entry is null.
        before, after = old[raised], new[raised]
        if (before is None) != (after is None):
            return f"entry of {_text(raised)} went from {before} to {after} when only its own total changed"
        # Kind 3: "(total of d - mean) / deviation" rises with the total of d.
        if before is not None and not (after - before) * amount > 0:
            return f"entry of {_text(raised)} went from {before} to {after} with its total raised by {amount}"

    elif kind == "steps":
        # Kind 3: "d itself is not one of them". The day and its lookback days are there twice, the day's own total raised
        # by one step and by two. With the same baseline, equal steps of the total are equal steps of the entry.
        day = int(about[0])
        values = [old[day], new[day], new[day + lookback + 1]]
        nulls = [value is None for value in values]
        if any(nulls) != all(nulls):
            return f"entries {values} for the same baseline"
        if not any(nulls):
            a, b, c = values
            if abs((b - a) - (c - b)) > _slack(a) + 2 * _slack(b) + _slack(c):
                return f"entries {values} for equal steps of the total"
    return None


# The changes. Each returns (name, changed input), None if there is nothing to change, or raises NoFit.

def _same(data, rng):
    days, (first, last) = _by_day(data), _range(data)
    values = [value for events in days.values() for _, value in events]
    factor = rng.choice([k for k in (-3, -2, -1, 1, 2, 3) if all(abs(k * v) <= 100 for v in values)])
    days = {day: [(second, factor * value) for second, value in events] for day, events in days.items()}
    sums = [sum(value for _, value in events) for events in days.values()]
    amounts = [rng.choice([-1, 1]) * rng.randint(1, 30)] + ([-rng.choice(sums)] if sums else [])
    rng.shuffle(amounts)
    for amount in amounts:
        try:
            shifted = {day: _raise(events, amount, rng) for day, events in days.items()}
        except NoFit:
            continue
        if amount and sum(map(len, shifted.values())) <= 100:
            days = shifted
            break

    room = 100 - sum(map(len, days.values()))
    result = {}
    for day, events in days.items():
        result[day] = []
        for second, value in events:
            second = rng.choice([second, 0, DAY - 1])
            part = rng.choice([-7, -2, 3, 8])
            pieces = [value]
            if room >= 2 and rng.random() < 0.5 and abs(value - 2 * part) <= 100:
                pieces = [part, part, value - 2 * part]
                room -= 2
            result[day] += [(second, piece) for piece in pieces]

    more = 100 - (last - first + 1)
    early = min(more, rng.randint(0, 4))
    late = min(more - early, rng.randint(0, 3))
    everything = [first - early, last + late, *result]
    moves = [m for m in [rng.randint(-400, 400) for _ in range(4)] + [0]
             if LOW < min(everything) + m and max(everything) + m < HIGH]
    moved = moves[0] if moves else 0
    if not moves:
        early, late = min(early, first - LOW), min(late, HIGH - last)
    result = {day + moved: events for day, events in result.items()}
    changed = _input(result, first - early + moved, last + late + moved, data["lookback"], rng)
    return f"same {moved} {1 if factor > 0 else -1}", changed


def _rearranged(data, rng):
    days, (first, last), lookback = _by_day(data), _range(data), data["lookback"]
    day = _pick(days, first, last, lookback, rng, varied=True)
    if day is None:
        return None
    window = range(day - lookback, day)
    full = [d for d in window if d in days]
    result = {d: events for d, events in days.items() if d not in window}
    inside = {d: days[d] for d in full}

    sums = {d: sum(value for _, value in inside[d]) for d in full}
    triples = [t for t in combinations(full[:12], 3)
               if sum(sums[d] for d in t) % 3 == 0 and all(3 * sums[d] != sum(sums[e] for e in t) for d in t)]
    if triples:
        three = rng.choice(triples)
        mean = sum(sums[d] for d in three) // 3
        try:
            mirrored = {d: _raise(inside[d], 2 * (mean - sums[d]), rng) for d in three}
            if len(data["events"]) + sum(len(mirrored[d]) - len(inside[d]) for d in three) <= 100:
                inside.update(mirrored)
        except NoFit:
            pass

    if full:
        places = [day - lookback] + rng.sample(window[1:], len(full) - 1)
        rng.shuffle(places)
        result.update((place, inside[d]) for place, d in zip(places, full))
    for outside in (day - lookback - 1, day + 1):
        if sum(map(len, result.values())) < 100 and LOW < outside < HIGH:
            extra = (rng.choice([0, DAY - 1]), rng.choice([-1, 1]) * rng.randint(20, 100))
            result[outside] = [*result.get(outside, []), extra]
    return f"rearranged {day}", _input(result, first, last, lookback, rng)


def _doubled(data, rng):
    days, (first, last), lookback = _by_day(data), _range(data), data["lookback"]
    start = end = _pick(days, first, last, lookback, rng, varied=True)
    if start is None or lookback > 30:
        return None

    def fits(low, high):
        used = sum(len(events) for d, events in days.items() if low - lookback <= d <= high)
        return first <= low and high <= last and 2 * used <= 100 and 2 * (high - low) + 1 <= 100

    if not fits(start, end):
        return None
    while fits(start - 1, end):
        start -= 1
    while fits(start, end + 1):
        end += 1
    result = {}
    for d, events in days.items():
        if start - lookback <= d <= end:
            place = start + 2 * (d - start)
            result[place] = result[place + 1] = events
    return f"doubled {start} {end}", _input(result, start, start + 2 * (end - start), 2 * lookback, rng)


def _touched(data, rng):
    days, (first, last), lookback = _by_day(data), _range(data), data["lookback"]
    raised = _pick(days, first, last, lookback, rng, varied=rng.random() < 0.4)
    if raised is None:
        return None
    amount = rng.choice([-1, 1]) * rng.randint(1, 40)
    result = {**days, raised: _raise(days[raised], amount, rng)}
    later = [d for d in days if raised < d <= last]
    emptied = rng.choice(later) if later else 0
    result.pop(emptied, None)
    return f"touched {raised} {amount} {emptied}", _input(result, first, last, lookback, rng)


def _steps(data, rng):
    days, (first, last), lookback = _by_day(data), _range(data), data["lookback"]
    day = _pick(days, first, last, lookback, rng, varied=True)
    if day is None:
        return None
    amount = rng.choice([-1, 1]) * rng.randint(3, 40)
    result = {}
    for d in range(day - lookback, day):
        if d in days:
            result[d] = result[d + lookback + 1] = days[d]
    result[day] = _raise(days[day], amount, rng)
    result[day + lookback + 1] = _raise(days[day], 2 * amount, rng)
    return f"steps {day}", _input(result, day, day + lookback + 1, lookback, rng)


# Helpers. A day's events are a list of (second of the UTC day, value).

def _utc(at):
    time = datetime.fromisoformat(at)
    minutes = int(time.utcoffset().total_seconds()) // 60
    second = time.hour * 3600 + time.minute * 60 + time.second - 60 * minutes
    return time.date().toordinal() + second // DAY, second % DAY


def _by_day(data):
    days = {}
    for event in data["events"]:
        day, second = _utc(event["at"])
        days.setdefault(day, []).append((second, event["value"]))
    return days


def _range(data):
    return date.fromisoformat(data["first_day"]).toordinal(), date.fromisoformat(data["last_day"]).toordinal()


def _text(day):
    return date.fromordinal(day).isoformat()


def _pick(days, first, last, lookback, rng, varied):
    """A day of the output with events, if possible one with different totals before it (varied) or without."""
    sums = {day: sum(value for _, value in events) for day, events in days.items()}
    options = [day for day in sorted(days) if first <= day <= last]
    if not options:
        return None
    wanted = [day for day in options
              if (len({sums[d] for d in range(day - lookback, day) if d in sums}) > 1) == varied]
    return rng.choice(wanted or options)


def _raise(events, amount, rng):
    """These events of one day, changed so that their sum is higher by `amount`."""
    events = list(events)
    for i in rng.sample(range(len(events)), len(events)):
        second, value = events[i]
        new = max(-100, min(100, value + amount))
        amount -= new - value
        events[i] = second, new
    while amount:
        if len(events) >= 100:
            raise NoFit
        part = max(-100, min(100, amount))
        events.append((rng.choice(events)[0], part))
        amount -= part
    return events


def _input(days, first, last, lookback, rng):
    events = [{"at": _at(day, second, rng), "value": value} for day, items in days.items() for second, value in items]
    if len(events) > 100 or not LOW <= first <= last <= HIGH or last - first + 1 > 100 or not 2 <= lookback <= 60:
        raise NoFit
    rng.shuffle(events)
    return {"events": events, "first_day": _text(first), "last_day": _text(last), "lookback": lookback}


def _at(day, second, rng):
    """This moment, written with any offset that keeps the local date within the allowed years."""
    options = [*OFFSETS, rng.randint(-720, 840), rng.randint(-720, 840)]
    fits = [o for o in options if LOW <= day + (second + 60 * o) // DAY <= HIGH]
    if not fits:
        raise NoFit
    crossing = [o for o in fits if not 0 <= second + 60 * o < DAY]
    offset = rng.choice(crossing if crossing and rng.random() < 0.6 else fits)
    shift, local = divmod(second + 60 * offset, DAY)
    zone = "Z" if offset == 0 else f"{'+' if offset > 0 else '-'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
    return f"{_text(day + shift)}T{local // 3600:02}:{local // 60 % 60:02}:{local % 60:02}{zone}"


def _slack(value):
    """How far an accepted entry may be from the exact value, a little widened as `value` is not the exact one."""
    return 1.1e-6 * max(1, abs(value))


def _close(a, b):
    if a is None or b is None:
        return a is b
    return abs(a - b) <= _slack(a) + _slack(b)


def _times(entry, factor):
    return None if entry is None else entry * factor
