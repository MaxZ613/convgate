"""Properties of daily_z that need no reference answer. The kinds are those of BRIEF.md."""
from datetime import date, datetime, time, timedelta, timezone
from math import inf, sqrt

OFFSETS = ["Z", "Z", "+00:00", "-00:00", "+14:00", "-12:00", "+05:30", "-03:30", "+05:45", "-09:30", "+02:00", "-05:00",
           "+09:00", "-08:00", "+00:30", "-00:45", "+12:45", "-11:59", "+13:59", "+00:01", "-00:01"]


def check(data, output):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    # Kind 1. "A list with one entry per calendar day from first_day to last_day, both included."
    if type(output) is not list or len(output) != (last - first).days + 1:
        return "not a list with one entry per day"
    # Kind 1. "Each entry is a number or null."
    for i, entry in enumerate(output):
        if entry is not None and (type(entry) not in (int, float) or not -inf < entry < inf):
            return f"entry {i} is neither a number nor null"
    # Kind 1, a bound. "null if d has no events, if its baseline has fewer than 2 totals": each number needs an event of its
    # own day, and two earlier days with events come before the first number.
    numbers = [entry for entry in output if entry is not None]
    if len(numbers) > max(0, len(data["events"]) - 2):
        return "more numbers than the events allow"
    # Kind 1, a bound. The totals are integers, so a baseline of n totals that are not all equal has a deviation of at least
    # 1 / sqrt(n), and a total is no further from the mean than all values together.
    reach = sum(abs(event["value"]) for event in data["events"])
    bound = reach * sqrt(min(data["lookback"], len(data["events"])))
    if any(abs(entry) > bound + _slack(entry) for entry in numbers):
        return "an entry is larger than the values allow"
    return None


def changes(data, rng):
    made = [("repeated baseline", _repeated(data, rng)), ("same totals", _same_totals(data, rng))]
    sign = rng.choice([-1, -1, 1])
    made.append(("scaled and moved" if sign > 0 else "mirrored and moved", _moved(data, rng, sign)))
    if rng.random() < 0.5:
        way = rng.choice([-1, 1])
        made.append(("own total up twice" if way > 0 else "own total down twice", _own(data, rng, way)))
    else:
        made.append(("other range", _other_range(data, rng)))
    return [(name, changed) for name, changed in made if changed is not None and _fits(changed)]


def compare(name, data, output, changed, changed_output):
    first = date.fromisoformat(data["first_day"])
    start = date.fromisoformat(changed["first_day"])
    i = (start - first).days

    if name == "repeated baseline":
        # Kinds 2 and 3. The days just before `start` are repeated once, so every day of the output has all totals of the
        # repeated stretch as its baseline, and its own total is one of them. "(total of d - mean) / standard deviation",
        # with "n - 1 in the denominator": over the n totals themselves, the entries add up to 0 and their squares to n - 1.
        numbers = [entry for entry in changed_output if entry is not None]
        # "null if its baseline has fewer than 2 totals": here the baseline has as many totals as there are days with events.
        if len(numbers) == 1:
            return "only one total of a repeated baseline has a score"
        if numbers:
            if abs(sum(numbers)) > sum(map(_slack, numbers)):
                return "the scores of a baseline's own totals don't add up to 0"
            slack = sum(2 * abs(z) * _slack(z) + _slack(z) ** 2 for z in numbers)
            if abs(sum(z * z for z in numbers) - (len(numbers) - 1)) > slack:
                return "the squared scores of a baseline's own totals don't add up to n - 1"
        # Kind 3. The baseline of `start` is still the same, and whether it gives a score does not depend on the day's total.
        if 0 <= i < len(output) and output[i] is not None and not numbers:
            return "a baseline that gave a score gives none when it is repeated"
        return None

    if name in ("same totals", "scaled and moved", "mirrored and moved"):
        # Kind 3. "same totals": the order of the events, how a UTC time is written, the time within the UTC day, how a day's
        # total is split over events, events out of reach of every baseline, and moving all dates together have no effect.
        # Kind 3. "scaled" and "mirrored": all totals are multiplied by one number and get the same number added, so
        # (total - mean) / deviation stays as it is, or changes only its sign if the factor is negative.
        sign = -1 if name.startswith("mirrored") else 1
        for n, (before, after) in enumerate(zip(output, changed_output)):
            if not _alike(before, None if after is None else sign * after):
                return f"entry {n} should be the same up to the sign of the change ({name})"
        return None

    if name in ("own total up twice", "own total down twice"):
        # Kind 3. "d itself is not one of them": only the total of d is raised, by k and, in a copy later on, by 2 k. The
        # entry is (total - mean) / deviation, so it moves by equal steps the same way, and it stays null if it was null.
        z = [output[i], changed_output[0], changed_output[-1]]
        if None in z:
            return None if z == [None] * 3 else "whether a day has a score depends on the size of its own total"
        way = 1 if "up" in name else -1
        if way * (z[1] - z[0]) <= 0 or way * (z[2] - z[1]) <= 0:
            return "the entry does not follow the day's own total"
        if abs(z[2] - 2 * z[1] + z[0]) > _slack(z[0]) + 2 * _slack(z[1]) + _slack(z[2]):
            return "equal steps of the day's own total give unequal steps of the entry"
        return None

    # Kind 3. "other range": first_day and last_day only say which days get an entry. "Events before first_day count towards
    # baselines like any others", so a day in both ranges has the same entry.
    for n, after in enumerate(changed_output):
        if 0 <= n + i < len(output) and not _alike(output[n + i], after):
            return f"the entry for a day depends on the range asked for (entry {n} of the changed input)"
    return None


def _slack(z):
    """How far an accepted entry may be from the exact value, with a little room for the graders' own rounding."""
    return 1.01e-6 * max(1, abs(z)) + 1e-10


def _alike(a, b):
    if a is None or b is None:
        return a is b
    return abs(a - b) <= _slack(a) + _slack(b)


def _utc_day(event):
    return datetime.fromisoformat(event["at"]).astimezone(timezone.utc).date()


def _later(event, days):
    """The same event some days later."""
    day = date.fromisoformat(event["at"][:10]) + timedelta(days=days)
    return {"at": day.isoformat() + event["at"][10:], "value": event["value"]}


def _fits(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    dates = [data["first_day"], data["last_day"], *(event["at"] for event in data["events"])]
    return (all("2000" <= text[:4] <= "2099" for text in dates) and 1 <= (last - first).days + 1 <= 100
            and len(data["events"]) <= 100 and all(abs(event["value"]) <= 100 for event in data["events"]))


def _repeated(data, rng):
    lookback, dated = data["lookback"], [(_utc_day(event), event) for event in data["events"]]
    days = {day for day, _ in dated}
    if not days:
        return None
    starts, weights = [], []
    start = min(days) + timedelta(days=1)
    while start <= min(max(days), min(days) + timedelta(days=400)) + timedelta(days=lookback):
        count = sum(start - timedelta(days=lookback) <= day < start for day in days)
        copied = sum(start - timedelta(days=lookback) <= day < start for day, _ in dated)
        if count and 2 * copied <= 100 and start.year >= 2000 and (start + timedelta(days=lookback)).year <= 2099:
            starts.append(start)
            weights.append(1 if count == 1 else 2 + 2 * min(count, 4) + 4 * (count < lookback))
        start += timedelta(days=1)
    if not starts:
        return None
    start = rng.choices(starts, weights)[0]
    window = [event for day, event in dated if start - timedelta(days=lookback) <= day < start]
    older = [event for day, event in dated if day < start - timedelta(days=lookback)]
    events = [dict(event) for event in window] + [_later(event, lookback) for event in window]
    events += [dict(event) for event in older[:100 - len(events)]]
    rng.shuffle(events)
    return {"events": events, "first_day": start.isoformat(),
            "last_day": (start + timedelta(days=lookback - 1)).isoformat(), "lookback": lookback}


def _same_totals(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    events, room = [], 100 - len(data["events"])
    move = rng.choice([0, 0, 1, -1, 7, 31, 59, 365, -366, rng.randint(-3000, 3000)])
    if not _fits({"events": [], "first_day": _iso(first, move), "last_day": _iso(last, move)}):
        move = 0
    if any(not 2000 <= (_utc_day(event) + timedelta(days=move + near)).year <= 2099
           for event in data["events"] for near in (-1, 1)):
        move = 0
    outside = [(first - timedelta(days=data["lookback"] + 1), 86399), (last + timedelta(days=1), 0),
               (first - timedelta(days=data["lookback"] + rng.randint(1, 5)), None)]
    for day, second in outside:
        at = _at(rng, day + timedelta(days=move), second)
        if room and at and rng.random() < 0.8:
            events.append({"at": at, "value": rng.choice([-1, 1]) * rng.randint(1, 100)})
            room -= 1
    for event in rng.sample(data["events"], len(data["events"])):
        day, value = _utc_day(event) + timedelta(days=move), event["value"]
        at = _at(rng, day) or _later(event, move)["at"]
        values = [value]
        if room >= 2 and rng.random() < 0.4:
            part = rng.randint(-((100 - value) // 2), (100 + value) // 2)
            if part:
                values = [part, part, value - 2 * part]
                room -= 2
        for n, piece in enumerate(values):
            if n == 2 and rng.random() < 0.3:
                at = _at(rng, day) or at
            events.append({"at": at, "value": piece})
    rng.shuffle(events)
    return {"events": events, "first_day": _iso(first, move), "last_day": _iso(last, move), "lookback": data["lookback"]}


def _moved(data, rng, sign):
    if not data["events"]:
        return None
    largest = max(1, max(abs(event["value"]) for event in data["events"]))
    factor = sign * rng.randint(1, min(5, 100 // largest))
    events = [{"at": event["at"], "value": factor * event["value"]} for event in data["events"]]
    one_of_day = {_utc_day(event): event["at"] for event in data["events"]}
    if len(events) + len(one_of_day) <= 100:
        extra = rng.choice([-1, 1]) * rng.randint(1, 100)
        events += [{"at": at, "value": extra} for at in one_of_day.values()]
    elif factor == 1:
        return None
    rng.shuffle(events)
    return {**data, "events": events}


def _own(data, rng, way):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    lookback, dated = data["lookback"], [(_utc_day(event), event) for event in data["events"]]
    days = {day for day, _ in dated}
    choices = [day for day in sorted(days) if first <= day <= last]
    if not choices:
        return None
    weights = [1 + 3 * min(2, sum(day - timedelta(days=lookback) <= other < day for other in days)) for day in choices]
    day = rng.choices(choices, weights)[0]
    block = [event for other, event in dated if day - timedelta(days=lookback) <= other <= day]
    at = next(event["at"] for other, event in dated if other == day)
    step = way * rng.choice([rng.randint(1, 50), 50])
    raised = {"at": at, "value": step}
    events = [dict(event) for event in block] + [raised]
    events += [_later(event, lookback + 1) for event in [*block, {"at": at, "value": 2 * step}]]
    rng.shuffle(events)
    return {"events": events, "first_day": day.isoformat(), "last_day": _iso(day, lookback + 1), "lookback": lookback}


def _other_range(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    length = (last - first).days + 1
    start = rng.randint(1, max(1, length // 2)) if length > 1 and rng.random() < 0.7 else -rng.randint(1, 5)
    end = rng.choice([-1, 0, 1, 2, 3])
    if start > length - 1 + end or start > length - 1:
        end = 0
    return {"events": [dict(event) for event in data["events"]], "first_day": _iso(first, start),
            "last_day": _iso(last, end), "lookback": data["lookback"]}


def _iso(day, days):
    return (day + timedelta(days=days)).isoformat()


def _at(rng, day, second=None):
    """A time on the UTC day `day`, often close to its edges, or None if no allowed time was found."""
    if second is None:
        second = rng.choice([0, 86399, rng.randint(0, 3599), rng.randint(82800, 86399), rng.randint(0, 86399)])
    moment = datetime.combine(day, time()) + timedelta(seconds=second)
    for offset in [rng.choice(OFFSETS), "Z", "+14:00", "-12:00"]:
        local = moment
        if offset != "Z":
            shift = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:6]))
            local = moment + shift if offset[0] == "+" else moment - shift
        if 2000 <= local.year <= 2099:
            return local.isoformat() + offset
    return None
