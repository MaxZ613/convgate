"""Properties of a right answer. The kinds are those of BRIEF.md: 1 facts, 2 conserved totals, 3 changes of the input."""
import re
from datetime import date, datetime, timedelta

LOW, HIGH = date(1900, 1, 1), date(2100, 12, 31)
ONE = timedelta(days=1)
LIMIT = 2**53 - 1


def check(data, output):
    # Kind 1, shape. Spec: "A list of pairs [day, total]", day is written YYYY-MM-DD, totals are integers.
    if type(output) is not list:
        return "not a list"
    for pair in output:
        if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
            return f"{pair!r} is not a [string, integer] pair"
        if not _is_date(pair[0]):
            return f"{pair[0]!r} is not a date written YYYY-MM-DD"
    days, totals = [pair[0] for pair in output], [pair[1] for pair in output]
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])

    # Kind 1, length. Spec: one pair for every calendar day from first_day to last_day, both included.
    if len(output) != (last - first).days + 1:
        return f"{len(output)} pairs for {(last - first).days + 1} days"
    # Kind 1, order and no repeats. Spec: one pair for every day, in date order.
    if any(a >= b for a, b in zip(days, days[1:])):
        return "the days are not in date order, each once"
    # Kind 1, bounds. Spec: the days run from first_day to last_day.
    if any(not data["first_day"] <= day <= data["last_day"] for day in days):
        return "a day outside first_day to last_day"

    # Kind 1, bounds. Spec: a total is a sum of values of events, each at most once.
    values = [event["value"] for event in data["events"]]
    low, high = sum(v for v in values if v < 0), sum(v for v in values if v > 0)
    if values and any(not low <= total <= high for total in totals):
        return "a total that no choice of the events adds up to"

    # Kind 2, the values are conserved. Spec: an event counts on its one day, events on other days are ignored, and an offset is
    # at most 14 hours. Used only if every event is more than a day inside or outside the range as written.
    inside = [_surely_inside(event["at"], first, last) for event in data["events"]]
    if None not in inside and sum(totals) != sum(v for v, within in zip(values, inside) if within):
        return "the totals don't add up to the values of the events in the range"
    return None


def changes(data, rng):
    made = [("rewritten", _rewritten(data, rng)), ("added", _added(data, rng)), ("range", _other_range(data, rng))]
    made.append(_multiplied(data, rng) if rng.random() < 0.5 else ("moved", _moved(data, rng)))
    return [(name, changed) for name, changed in made if changed]


def compare(name, data, output, changed, changed_output):
    before, after = dict(output), dict(changed_output)

    # Kind 3, no effect. Spec: local time is UTC plus the offset, so adding the same minutes to both leaves the event's UTC time
    # as it was; events are in no particular order.
    if name == "rewritten":
        if before != after:
            return "the same events with other offsets, in another order, give other totals"

    # Kind 3, items added whose whole effect the spec states. Spec: Z, +00:00 and -00:00 mean UTC, so the event counts on the
    # day written in it; the total is the sum of the values; events on other days are ignored.
    elif name == "added":
        rise = dict.fromkeys(before, 0)
        for event in changed["events"][len(data["events"]):]:
            if event["at"][:10] in rise:
                rise[event["at"][:10]] += event["value"]
        for day in before:
            if after[day] - before[day] != rise[day]:
                return f"{day}: UTC events of {rise[day]} added, but the total rose by {after[day] - before[day]}"

    # Kind 3, no effect on the days in both ranges. Spec: a day's total is the sum over the events on that day.
    elif name == "range":
        for day in before.keys() & after.keys():
            if before[day] != after[day]:
                return f"{day}: the total depends on first_day or last_day"

    # Kind 3, a shift. Spec: totals are per calendar day, so moving the events and the range by the same number of days moves the
    # totals along with them.
    elif name == "moved":
        if [total for _, total in output] != [total for _, total in changed_output]:
            return "everything moved by whole days, but the totals changed"

    # Kind 3, a scale. Spec: the total is the sum of value over all events on that day.
    elif name.startswith("times "):
        factor = int(name.split()[1])
        for day in before:
            if after[day] != factor * before[day]:
                return f"{day}: the total did not become {factor} times as large"
    return None


def _rewritten(data, rng):
    if not data["events"]:
        return None
    events = [{"at": _with_other_offset(event["at"], rng), "value": event["value"]} for event in data["events"]]
    rng.shuffle(events)
    return {**data, "events": events}


def _with_other_offset(at, rng):
    old = 0 if at[19:] == "Z" else (-1 if at[19] == "-" else 1) * (int(at[20:22]) * 60 + int(at[23:25]))
    for _ in range(5):
        size = rng.choice([0, rng.randint(1, 59), rng.randint(60, 840), rng.randint(60, 840), rng.randint(721, 840), 840,
                           rng.randint(1, 13) * 60 + 30])
        sign = rng.choice("+-")
        new = -size if sign == "-" else size
        try:
            local = datetime.fromisoformat(at[:19]) + timedelta(minutes=new - old)
        except OverflowError:
            continue
        if LOW <= local.date() <= HIGH:
            zone = "Z" if size == 0 and rng.random() < 0.5 else f"{sign}{size // 60:02}:{size % 60:02}"
            return local.isoformat() + zone
    return at


def _added(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    some_day = first + timedelta(days=rng.randint(0, (last - first).days))
    times = [(first, "00:00:00"), (last, "23:59:59"), (some_day, rng.choice(["00:00:00", "23:59:59"]))]
    times += [(day, time) for day, time in [(first - ONE, "23:59:59"), (last + ONE, "00:00:00")] if LOW <= day <= HIGH]
    rng.shuffle(times)
    times = times[:100 - len(data["events"])]
    most = min(999, (LIMIT - _size(data)) // 5)
    if not times or most < 1:
        return None
    new = [{"at": f"{day.isoformat()}T{time}{rng.choice(['Z', 'Z', '+00:00', '-00:00'])}",
            "value": rng.choice([-1, 1]) * rng.randint(1, most)} for day, time in times]
    return {**data, "events": data["events"] + new}


def _other_range(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    days = [date.fromisoformat(event["at"][:10]) for event in data["events"]]
    if days and rng.random() < 0.75:
        start = max(LOW, min(first, min(days) - ONE))
        end = min(HIGH, max(last, max(days) + ONE))
        if (start, end) != (first, last) and (end - start).days < 400:
            return _with_range(data, start, end)
    for _ in range(10):
        start = first + timedelta(days=rng.randint(-3, (last - first).days))
        end = max(start, last + timedelta(days=rng.randint(-3, 3)))
        start, end = max(LOW, start), min(HIGH, end)
        if (start, end) != (first, last) and (end - start).days < 400:
            return _with_range(data, start, end)
    return None


def _moved(data, rng):
    texts = [event["at"][:10] for event in data["events"]] + [data["first_day"], data["last_day"]]
    low = (LOW - date.fromisoformat(min(texts))).days
    high = (HIGH - date.fromisoformat(max(texts))).days
    near = rng.random() < 0.5
    days = rng.randint(max(low, -400), min(high, 400)) if near else rng.randint(low, high)
    if days == 0:
        return None

    def move(text):
        return (date.fromisoformat(text[:10]) + timedelta(days=days)).isoformat() + text[10:]

    return {"events": [{"at": move(event["at"]), "value": event["value"]} for event in data["events"]],
            "first_day": move(data["first_day"]), "last_day": move(data["last_day"])}


def _multiplied(data, rng):
    """Every value times a number, and, if they fit, every event listed twice."""
    if not data["events"]:
        return "times 1", None
    by = rng.choice([-1, -2, 3])
    copies = 2 if len(data["events"]) <= 50 else 1
    if _size(data) * abs(by) * copies > LIMIT:
        by, copies = -1, 1
    events = [{"at": event["at"], "value": event["value"] * by} for event in data["events"] for _ in range(copies)]
    return f"times {by * copies}", {**data, "events": events}


def _with_range(data, first, last):
    return {**data, "first_day": first.isoformat(), "last_day": last.isoformat()}


def _size(data):
    values = [event["value"] for event in data["events"]]
    return max(sum(v for v in values if v > 0), -sum(v for v in values if v < 0))


def _is_date(text):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _surely_inside(at, first, last):
    """True or False if the written date alone tells, as UTC is at most one date away from it, else None."""
    day = date.fromisoformat(at[:10])
    if first < day < last:
        return True
    if day < first - ONE or day > last + ONE:
        return False
    return None
