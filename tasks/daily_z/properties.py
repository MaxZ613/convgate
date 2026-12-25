"""What must hold for any right answer to daily_z, without knowing the answer."""
from datetime import date, datetime, timedelta, timezone
from math import isfinite, sqrt

DAY = timedelta(days=1)


def check(data, output):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    # Kind 1 (length): one entry per day, both ends included.
    if type(output) is not list or len(output) != (last - first).days + 1:
        return "not one entry per day"
    # Kind 1 (shape): a number or null.
    for i, entry in enumerate(output):
        if entry is not None and (type(entry) not in (int, float) or not isfinite(entry)):
            return f"entry {i}: neither a number nor null"
    # Kind 1 (bound): a scored day has an event, so there can't be more scores than events.
    if sum(entry is not None for entry in output) > len(data["events"]):
        return "more scores than events"
    # Kind 1 (bound): an offset moves an event by a day at most, so a scored day has an event written within a day of it.
    near = {date.fromisoformat(event["at"][:10]) + n * DAY for event in data["events"] for n in (-1, 0, 1)}
    for i, entry in enumerate(output):
        if entry is not None and first + i * DAY not in near:
            return f"entry {i}: a score, but no event is near this day"
    return None


def _moment(event):
    return datetime.fromisoformat(event["at"]).astimezone(timezone.utc).replace(tzinfo=None)


def _event(moment, value, rng):
    offset = rng.choice([0, 0, 60, -90, 330, -480, 840, -720, rng.randint(-720, 840)])
    text = (moment + timedelta(minutes=offset)).isoformat()
    mark = "Z" if offset == 0 else f"{'+' if offset > 0 else '-'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
    return {"at": text + mark, "value": value}


def changes(data, rng):
    made = [("same", _same(data, rng)), ("affine", _affine(data, rng)), ("days", _days(data, rng)),
            ("doubled", _doubled(data, rng))]
    return [(name, changed) for name, changed in made if changed and _fits(changed)]


def _fits(data):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    return (len(data["events"]) <= 100 and data["lookback"] <= 60 and first <= last and (last - first).days < 100
            and 2000 <= first.year and last.year <= 2099
            and all(2000 <= int(event["at"][:4]) <= 2099 and abs(event["value"]) <= 100 for event in data["events"]))


def _same(data, rng):
    """Other offsets, order and date; events split in two; days added at both ends; events no baseline can reach."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    move = timedelta(days=rng.choice([0, 1, 29, 366, -1, -31, -365, rng.randint(-400, 400)]))
    before, after = 1, rng.randint(0, 2)
    if not 2002 <= first.year <= 2097:
        move = timedelta(0)
    reach = datetime.combine(first - (before + data["lookback"]) * DAY, datetime.min.time())
    close = datetime.combine(last + (after + 1) * DAY, datetime.min.time())
    events = []
    for event in data["events"]:
        moment, value = _moment(event), event["value"]
        part = rng.choice([-2, -1, 1, 2, value // 2]) if rng.random() < 0.4 and abs(value) < 98 else 0
        events.append(_event(moment + move, value - part, rng))
        if part:  # each event counts, also with the same `at`
            events.append({"at": events[-1]["at"], "value": part} if rng.random() < 0.7 else _event(moment + move, part, rng))
    for moment in reach - timedelta(seconds=1), reach - timedelta(days=1.5), close:
        events.append(_event(moment + move, rng.choice([-60, -20, 25, 70]), rng))
    rng.shuffle(events)
    return data | {"events": events, "first_day": (first + move - before * DAY).isoformat(),
                   "last_day": (last + move + after * DAY).isoformat()}


def _affine(data, rng):
    """All values times 1, 2 or -1, and the same amount added to the total of every day that has events."""
    factor, more = rng.choice([1, 2, -1, -1]), rng.choice([-5, -2, -1, 1, 2, 3, 40])
    if any(abs(event["value"] * factor) > 100 for event in data["events"]):
        factor = -1
    one_a_day = {_moment(event).date(): event["at"] for event in data["events"]}
    events = [{"at": event["at"], "value": event["value"] * factor} for event in data["events"]]
    return data | {"events": events + [{"at": at, "value": more} for at in one_a_day.values()]}


def _targets(data, rng):
    """Days of the output with events, so far apart that none is in another's baseline."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    days = sorted({_moment(event).date() for event in data["events"]}, reverse=True)
    chosen = []
    for day in days[rng.choice([0, 0, 1, 2]):]:
        if first <= day <= last and (not chosen or (chosen[-1] - day).days > data["lookback"]):
            chosen.append(day)
    return chosen


def _days(data, rng):
    """Some days get a much larger total, others lose all their events."""
    raised, removed = {}, set()
    for day in _targets(data, rng):
        if rng.random() < 0.75:
            raised[day] = rng.randint(1, 4)
        else:
            removed.add(day)
    if not raised and not removed:
        return None
    events = [dict(event) for event in data["events"] if _moment(event).date() not in removed]
    for day, times in raised.items():
        events += [_event(datetime.combine(day, datetime.min.time()) + timedelta(hours=9), 100, rng)] * times
    return data | {"events": events}


def _doubled(data, rng):
    """Every day becomes two days with the same events, and `lookback` doubles."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    events = []
    for event in data["events"]:
        moment = _moment(event)
        step = moment.date() - first
        events += [_event(moment + step, event["value"], rng), _event(moment + step + DAY, event["value"], rng)]
    return data | {"events": events, "lookback": 2 * data["lookback"],
                   "last_day": (first + 2 * (last - first) + DAY).isoformat()}


def _close(a, b):
    if a is None or b is None:
        return a is b
    return abs(a - b) <= 4e-6 * max(1, abs(a), abs(b))


def compare(name, data, output, changed, changed_output):
    first = date.fromisoformat(data["first_day"])
    if name == "same":
        # Kind 3: the same moments in other offsets and another order, all dates moved alike, an event split into parts of
        # the same sum, more days in the output, and events before every baseline or after the last day: no effect.
        for i, (old, new) in enumerate(zip(output, changed_output[1:])):  # one day was added in front
            if not _close(old, new):
                return f"same: entry {i} went from {old} to {new}"
        return None
    if name == "affine":
        # Kind 3: the score is (total - mean) / deviation. The same amount added to every total leaves it alone, a factor
        # leaves its size alone, and a negative factor turns its sign. Days without events have no total to add to.
        sign = 1
        for old, new in zip(data["events"], changed["events"]):
            if old["value"]:
                sign = 1 if new["value"] * old["value"] > 0 else -1
        for i, (old, new) in enumerate(zip(output, changed_output)):
            if not _close(None if old is None else sign * old, new):
                return f"affine: entry {i} went from {old} to {new}"
        return None
    if name == "doubled":
        # Kind 3: a baseline with every total twice has the same mean, and with n - 1 in the denominator a smaller deviation:
        # the variance shrinks by (2n - 2) / (2n - 1), with n from 2 to `lookback`. Only these bounds are used.
        low, high = sqrt((2 * data["lookback"] - 1) / (2 * data["lookback"] - 2)), sqrt(3 / 2)
        for i, old in enumerate(output):
            new = changed_output[2 * i]
            if (old is None) != (new is None):
                return f"doubled: entry {i} went from {old} to {new}"
            if old is not None:
                slack = 4e-6 * max(1, abs(old), abs(new))
                if not low * abs(old) - slack <= abs(new) <= high * abs(old) + slack or old * new < -slack:
                    return f"doubled: entry {i} went from {old} to {new}"
        return None
    if name == "days":
        old_sums, new_sums = _sums(data), _sums(changed)
        touched = {(day - first).days: new_sums.get(day, 0) - old_sums.get(day, 0) if day in new_sums else None
                   for day in old_sums if day not in new_sums or new_sums[day] != old_sums[day]}
        spread = sum(abs(event["value"]) for event in data["events"])  # no two totals are further apart
        for i, (old, new) in enumerate(zip(output, changed_output)):
            if i in touched:
                if touched[i] is None:
                    # Kind 3: a day that loses its events gets null.
                    if new is not None:
                        return f"days: entry {i} is a score without events"
                elif old is None or new is None:
                    # Kind 3: the day itself is not in its baseline, so a larger total can't make or unmake a score.
                    if old is not new:
                        return f"days: entry {i} went from {old} to {new}"
                # Kind 3 (a bound): the score grows by the added amount / deviation, and the deviation of numbers that lie
                # within `spread` is at most spread / sqrt(2).
                elif new - old < touched[i] * sqrt(2) / spread * 0.999 - 1e-5 * max(1, abs(old), abs(new)) or new <= old:
                    return f"days: entry {i} went from {old} to {new}, too little for a much larger total"
            elif not any(i - data["lookback"] <= day < i for day in touched):
                # Kind 3: a day only counts for itself and the `lookback` days after it.
                if not _close(old, new):
                    return f"days: entry {i} changed, though its baseline did not"
    return None


def _sums(data):
    sums = {}
    for event in data["events"]:
        day = _moment(event).date()
        sums[day] = sums.get(day, 0) + event["value"]
    return sums
