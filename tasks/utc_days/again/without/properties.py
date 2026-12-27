"""Properties of a right answer to utc_days. Each says its kind (1, 2 or 3) and the rule of the spec it rests on."""
import re
from datetime import date, datetime, timedelta

LOW, HIGH = date(1900, 1, 1), date(2100, 12, 31)
BIG = 2**53
MOST_EVENTS, MOST_DAYS = 100, 400
ONE = timedelta(days=1)


def check(data, output):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    values = [event["value"] for event in data["events"]]

    # Kind 1, shape: "a list of pairs [day, total]", day written YYYY-MM-DD, "totals are integers (1, not 1.0)".
    if type(output) is not list:
        return "the output is not a list"
    for pair in output:
        if type(pair) is not list or len(pair) != 2 or type(pair[0]) is not str or type(pair[1]) is not int:
            return f"{pair!r} is not a [string, integer] pair"
        if not _is_day(pair[0]):
            return f"{pair[0]!r} is not a day written YYYY-MM-DD"

    # Kind 1, length: "one for every calendar day from first_day to last_day, both included".
    if len(output) != (last - first).days + 1:
        return f"{len(output)} pairs for the days {first} to {last}"

    # Kind 1, order and no repeats: "in date order", one pair for each day.
    for (day, _), (following, _) in zip(output, output[1:]):
        if day >= following:
            return f"{following} is listed after {day}"

    # Kind 1, bounds: the days listed are "from first_day to last_day".
    for day, _ in output:
        if not data["first_day"] <= day <= data["last_day"]:
            return f"{day} is not from {first} to {last}"

    # Kind 1, bounds: a total is a sum over some of the events, each counted once.
    least, most = sum(v for v in values if v < 0), sum(v for v in values if v > 0)
    for day, total in output:
        if not least <= total <= most:
            return f"{day}: no choice of events adds up to {total}"

    # Kind 2: every event counts once, on one day, unless it is on another day than those listed. An offset is at most 14
    # hours, so an event written with a date more than a day inside the range is in it, and one more than a day outside is not.
    # The others may be in or out.
    least = most = 0
    for event in data["events"]:
        written, value = date.fromisoformat(event["at"][:10]), event["value"]
        if first < written < last:
            least, most = least + value, most + value
        elif (first - written).days <= 1 and (written - last).days <= 1:
            least, most = least + min(value, 0), most + max(value, 0)
    whole = sum(total for _, total in output)
    if not least <= whole <= most:
        return f"all totals add up to {whole}, but the events in the range to something from {least} to {most}"
    return None


def changes(data, rng):
    made = [("rewritten", _rewritten(data, rng)), ("added", _added(data, rng)), ("window", _window(data, rng)),
            ("moved", _moved(data, rng))]
    return [(name, changed) for name, changed in made if changed]


def compare(name, data, output, changed, changed_output):
    before, after = dict(output), dict(changed_output)

    # Kind 3, a new order, the same instants with other offsets, and an event cut into several at the same instant whose values
    # add up to its value: nothing changes. "events is in no particular order"; local time "is UTC plus the offset", and
    # an event belongs to its day in UTC; a total is the sum of value over all events on the day.
    if name == "rewritten":
        if output != changed_output:
            return "the answer changed with the order, the offsets or the cutting up of events at the same instants"

    # Kind 3, items added: each new event is written with Z, so its day is the one written. It adds its value to the total of
    # that day, or has no effect if the day is not listed ("events on other days are ignored").
    if name == "added":
        grown = dict.fromkeys(before, 0)
        for event in changed["events"][len(data["events"]):]:
            if event["at"][:10] in grown:
                grown[event["at"][:10]] += event["value"]
        for day in before:
            if after[day] - before[day] != grown[day]:
                return f"{day}: the added events change the total by {after[day] - before[day]}, not {grown[day]}"

    # Kind 3, another first_day and last_day: a day listed both times keeps its total, which depends only on the events of
    # that day.
    if name == "window":
        for day in before:
            if changed["first_day"] <= day <= changed["last_day"] and after[day] != before[day]:
                return f"{day}: total {before[day]}, but {after[day]} with other days around it"

    # Kind 3, a shift and a scale: every date, in the events and the range, moves by the same number of days, and every value
    # changes its sign. So every listed day moves by that number of days, and its total changes its sign.
    if name == "moved":
        by = date.fromisoformat(changed["first_day"]) - date.fromisoformat(data["first_day"])
        for (day, total), (new_day, new_total) in zip(output, changed_output):
            if date.fromisoformat(new_day) - date.fromisoformat(day) != by:
                return f"{day} became {new_day} when all dates moved by {by.days} days"
            if new_total != -total:
                return f"{day}: total {total}, but {new_total} when moved by {by.days} days with all signs changed"
    return None


def _is_day(text):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _other_offset(at, rng):
    """The same instant written with another offset; as it was if no try gives an allowed date."""
    zone = at[19:]
    old = 0 if zone == "Z" else (int(zone[1:3]) * 60 + int(zone[4:])) * (-1 if zone[0] == "-" else 1)
    for _ in range(10):
        new = rng.choice((0, 840, -840, 345, -210, 30, -30, *(rng.randint(-840, 840) for _ in range(7))))
        if new == old:
            continue
        local = datetime.fromisoformat(at[:19]) + timedelta(minutes=new - old)
        if LOW <= local.date() <= HIGH:
            size = f"{abs(new) // 60:02}:{abs(new) % 60:02}"
            return local.isoformat() + (("-" if new < 0 else "+") + size if new else rng.choice(("Z", "+00:00", "-00:00")))
    return at


def _rewritten(data, rng):
    room, events = MOST_EVENTS - len(data["events"]), []
    for event in data["events"]:
        at, value = _other_offset(event["at"], rng), event["value"]
        pieces = [value]
        if room >= 2 and rng.random() < 0.5:
            room -= 2
            piece = abs(value) // rng.randint(2, 4) * (-1 if value < 0 else 1)
            pieces = [piece, piece, value - 2 * piece]
        events += [{"at": at, "value": piece} for piece in pieces]
    rng.shuffle(events)
    return {**data, "events": events}


def _added(data, rng):
    """New events in the first and the last second of days, always around both ends of the range."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    values = [event["value"] for event in data["events"]]
    used = max(sum(v for v in values if v > 0), -sum(v for v in values if v < 0))
    inside = first + timedelta(days=rng.randint(0, (last - first).days))
    wanted = [(first, "00:00:00"), (last, "23:59:59"), (first - ONE, "23:59:59"), (last + ONE, "00:00:00"),
              (inside, "00:00:00"), (inside, "23:59:59"),
              (inside, f"{rng.randrange(24):02}:{rng.randrange(60):02}:{rng.randrange(60):02}")]
    wanted = [(day, time) for day, time in wanted if LOW <= day <= HIGH]
    rng.shuffle(wanted)
    wanted = wanted[:MOST_EVENTS - len(values)]
    most = min(5000, (BIG - 1 - used) // len(wanted)) if wanted else 0
    if most < 1:
        return None
    new = [{"at": f"{day.isoformat()}T{time}Z", "value": rng.randint(1, most) * rng.choice((1, -1))} for day, time in wanted]
    return {**data, "events": [dict(event) for event in data["events"]] + new}


def _window(data, rng):
    """Another range that shares at least one day with the old one."""
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    days = (last - first).days
    for _ in range(10):
        new_first = first + timedelta(days=rng.choice((-1, -2, -rng.randint(1, 9), rng.randint(0, days))))
        new_last = last + timedelta(days=rng.choice((1, 2, rng.randint(1, 9), -rng.randint(0, days))))
        if (LOW <= new_first <= new_last <= HIGH and (new_last - new_first).days < MOST_DAYS
                and new_first <= last and new_last >= first and (new_first, new_last) != (first, last)):
            return {**data, "first_day": new_first.isoformat(), "last_day": new_last.isoformat()}
    return None


def _moved(data, rng):
    first, last = date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])
    dates = [first, last, *(date.fromisoformat(event["at"][:10]) for event in data["events"])]
    least, most = (LOW - min(dates)).days, (HIGH - max(dates)).days
    by = rng.randint(least, most)
    if rng.random() < 0.6:  # the range then holds or touches the end of a February or of a year
        year = rng.choice((1900, 2000, 2100, rng.randint(1900, 2100)))
        target = rng.choice((date(year, 2, 28), date(year, 3, 1), date(year, 12, 31)))
        by = min(max((target - first).days - rng.randint(0, (last - first).days), least), most)
    move = timedelta(days=by)
    events = [{"at": (date.fromisoformat(event["at"][:10]) + move).isoformat() + event["at"][10:], "value": -event["value"]}
              for event in data["events"]]
    return {"events": events, "first_day": (first + move).isoformat(), "last_day": (last + move).isoformat()}
