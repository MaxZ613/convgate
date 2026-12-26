"""Properties of utc_days that need no reference answer."""
import re
from datetime import date, datetime, timedelta

LOWEST, HIGHEST = date(1900, 1, 1), date(2100, 12, 31)
BIG = 2**53
ONE_DAY = timedelta(days=1)
TARGETS = [date(*d) for d in (
    (1900, 1, 1), (1900, 3, 1), (1970, 1, 1), (2000, 2, 29), (2000, 12, 31), (2023, 3, 1), (2024, 2, 29), (2024, 3, 10),
    (2024, 11, 3), (2025, 1, 1), (2100, 3, 1), (2100, 12, 31))]


def check(data, output):
    """Why `output` can't be right, or None."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    values = [event["value"] for event in data["events"]]
    gains, losses = sum(v for v in values if v > 0), sum(v for v in values if v < 0)

    # Kind 1, shape: a list of pairs [day, total], day written YYYY-MM-DD, total an integer.
    if type(output) is not list:
        return "the output is not a list"
    for pair in output:
        if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
            return f"{pair!r} is not a [string, integer] pair"
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", pair[0]):
            return f"{pair[0]!r} is not written YYYY-MM-DD"

    # Kind 1, length: one pair for every calendar day from first_day to last_day, both included.
    if len(output) != (last - first).days + 1:
        return f"{len(output)} pairs for {(last - first).days + 1} days"

    # Kind 1, bounds: every day listed is a calendar day from first_day to last_day.
    days = []
    for text, _ in output:
        try:
            days.append(date.fromisoformat(text))
        except ValueError:
            return f"{text} is not a calendar day"
        if not first <= days[-1] <= last:
            return f"{text} is outside the range"

    # Kind 1, order and no repeats: the days are in date order.
    for before, after in zip(days, days[1:]):
        if before >= after:
            return f"{after} comes after {before}"

    # Kind 1, bounds: an event counts on one day at most, so the totals above zero add up to no more than the values above
    # zero, and the same below zero. Left out where the two bounds meet.
    totals = [total for _, total in output]
    if losses < gains:
        if sum(t for t in totals if t > 0) > gains:
            return "the positive totals exceed all positive values"
        if sum(t for t in totals if t < 0) < losses:
            return "the negative totals exceed all negative values"

    # Kind 2: every event belongs to one day. An offset is at most 14 hours, so an event written at least a day inside both
    # ends is in the range. If all are, the totals add up to the values.
    if all(first < date.fromisoformat(event["at"][:10]) < last for event in data["events"]):
        if sum(totals) != sum(values):
            return f"the totals add up to {sum(totals)}, the values to {sum(values)}"
    return None


def changes(data, rng):
    """[(name, changed input)]"""
    made = [("same moments", _same_moments(data, rng)), ("events at the ends", _events_at_the_ends(data, rng))]
    others = [("other dates, values negated", _other_dates), ("other range", _other_range), ("split events", _split_events)]
    made += [(name, change(data, rng)) for name, change in rng.sample(others, 2)]
    return [(name, changed) for name, changed in made if changed is not None]


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    before, after = dict(map(tuple, output)), dict(map(tuple, changed_output))

    # Kind 3, no effect: an event belongs to its day in UTC, which is local time minus the offset, so writing the same moment
    # with another offset changes nothing. Events are in no particular order, so a new order changes nothing.
    if name == "same moments":
        if before != after:
            return f"the same moments written with other offsets, in another order: {_difference(before, after)}"

    # Kind 3, items added: one event with Z on a listed day adds its value to that day's total, as a total is the sum over the
    # events of the day. Events with Z on the day before first_day and the day after last_day are ignored.
    if name == "events at the ends":
        added = changed["events"][len(data["events"])]
        day = added["at"][:10]
        if after[day] - before[day] != added["value"]:
            return f"{added} was added, and the total of {day} went from {before[day]} to {after[day]}"
        if any(after[other] != before[other] for other in before if other != day):
            return f"events on {day} and outside the range were added: {_difference(before, after)}"

    # Kind 3, a shift and a scale: all dates moved by the same number of days move the listed days alone, and a sum of negated
    # values is the negated sum.
    if name == "other dates, values negated":
        if [-total for _, total in output] != [total for _, total in changed_output]:
            return "all dates moved by the same number of days and all values negated, but the totals are not the negated ones"

    # Kind 3, no effect: a day's total depends on the events of that day alone, so a day in both ranges keeps its total.
    if name == "other range":
        shared = before.keys() & after.keys()
        if any(before[day] != after[day] for day in shared):
            return f"another range: {_difference({d: before[d] for d in shared}, after)}"

    # Kind 3, no effect: a total is a sum over all events of the day, so an event may be given as two at the same time whose
    # values add up to its value.
    if name == "split events":
        if before != after:
            return f"events split in two: {_difference(before, after)}"
    return None


def _difference(before, after):
    day = min(day for day in before if before[day] != after.get(day))
    return f"the total of {day} went from {before[day]} to {after.get(day)}"


def _with(data, **new):
    return {"events": [dict(event) for event in data["events"]], "first_day": data["first_day"], "last_day": data["last_day"], **new}


def _allowed(day):
    return LOWEST <= day <= HIGHEST


def _same_moments(data, rng):
    if not data["events"]:
        return None
    events = []
    for event in data["events"]:
        at = event["at"]
        local, zone = datetime.fromisoformat(at[:19]), at[19:]
        old = 0 if zone == "Z" else (int(zone[1:3]) * 60 + int(zone[4:6])) * (-1 if zone[0] == "-" else 1)
        for _ in range(4):
            sign, minutes = rng.choice("+-"), _minutes(rng)
            moved = local + timedelta(minutes=(-minutes if sign == "-" else minutes) - old)
            if _allowed(moved.date()):
                zone = "Z" if minutes == 0 and rng.random() < 0.5 else f"{sign}{minutes // 60:02}:{minutes % 60:02}"
                at = moved.isoformat() + zone
                break
        events.append({"at": at, "value": event["value"]})
    rng.shuffle(events)
    return _with(data, events=events)


def _minutes(rng):
    kind = rng.random()
    if kind < 0.15:
        return 0
    if kind < 0.3:
        return rng.randint(1, 59)
    if kind < 0.4:
        return rng.choice((840, 839, 780))
    return rng.randint(0, 13) * 60 + rng.choice((0, 15, 30, 45, 59, rng.randint(1, 59)))


def _events_at_the_ends(data, rng):
    values = [event["value"] for event in data["events"]]
    room = BIG - 1 - max(sum(v for v in values if v > 0), -sum(v for v in values if v < 0))
    if room < 3 or len(values) > 97:
        return None
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    top = min(room // 3, 5000)

    def event(day, time):
        return {"at": f"{day.isoformat()}T{time}Z", "value": rng.choice((-1, 1)) * rng.randint(max(1, top // 2), top)}

    inside = first + timedelta(days=rng.randint(0, (last - first).days))
    added = [event(*rng.choice(((first, "00:00:00"), (last, "23:59:59"), (inside, rng.choice(("00:00:00", "23:59:59"))))))]
    if _allowed(first - ONE_DAY):
        added.append(event(first - ONE_DAY, "23:59:59"))
    if _allowed(last + ONE_DAY):
        added.append(event(last + ONE_DAY, "00:00:00"))
    return _with(data, events=[dict(e) for e in data["events"]] + added)


def _other_dates(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    dates = [first, last, *(date.fromisoformat(event["at"][:10]) for event in data["events"])]
    least, most = (LOWEST - min(dates)).days, (HIGHEST - max(dates)).days
    wanted = (rng.choice(TARGETS) - first).days - rng.randint(0, (last - first).days)
    move = timedelta(days=min(max(wanted, least), most))
    events = [{"at": (date.fromisoformat(event["at"][:10]) + move).isoformat() + event["at"][10:], "value": -event["value"]}
              for event in data["events"]]
    return _with(data, events=events, first_day=(first + move).isoformat(), last_day=(last + move).isoformat())


def _other_range(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    fits = []
    for low in range(-2, 3):
        for high in range(-2, 3):
            new_first, new_last = first + timedelta(days=low), last + timedelta(days=high)
            if (low or high) and _allowed(new_first) and _allowed(new_last) and (new_last - new_first).days < 400:
                if new_first <= new_last and new_first <= last and first <= new_last:
                    fits.append((new_first, new_last))
    if not fits:
        return None
    new_first, new_last = rng.choice(fits)
    return _with(data, first_day=new_first.isoformat(), last_day=new_last.isoformat())


def _split_events(data, rng):
    events = data["events"]
    if not events or len(events) > 99:
        return None
    chosen = set(rng.sample(range(len(events)), min(len(events), 100 - len(events))))
    split = []
    for n, event in enumerate(events):
        half = event["value"] // 2 if event["value"] >= 0 else -(-event["value"] // 2)
        parts = (half, event["value"] - half) if n in chosen else (event["value"],)
        split += [{"at": event["at"], "value": part} for part in parts]
    return _with(data, events=split)
