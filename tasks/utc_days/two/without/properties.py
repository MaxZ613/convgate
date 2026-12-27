"""Properties of a right answer to spec.md, without a reference answer."""
import re
from collections import Counter
from datetime import date, datetime, timedelta

BIG = 2**53
LOWEST, HIGHEST = date(1900, 1, 1), date(2100, 12, 31)
DAY = timedelta(days=1)
PLACES = [date(1900, 3, 1), date(1969, 12, 31), date(1970, 1, 1), date(1999, 12, 31), date(2000, 2, 29), date(2023, 3, 1),
          date(2024, 2, 29), date(2024, 3, 10), date(2024, 11, 3), date(2100, 3, 1)]
OFFSETS = [-840, -765, -720, -570, -300, -210, -90, -59, -30, -1, 0, 0, 1, 30, 59, 90, 330, 345, 540, 765, 780, 840]


def check(data, output):
    # Kind 1, shape: "A list of pairs [day, total]", "day is written YYYY-MM-DD", "Totals are integers (1, not 1.0)".
    if type(output) is not list:
        return "the output is not a list"
    for pair in output:
        if type(pair) is not list or len(pair) != 2:
            return f"{pair!r} is not a pair [day, total]"
        if not _is_day(pair[0]):
            return f"{pair[0]!r} is not a day written YYYY-MM-DD"
        if type(pair[1]) is not int:
            return f"the total {pair[1]!r} is not an integer"
    days = [day for day, _ in output]
    # Kind 1, length: "one for every calendar day from first_day to last_day, both included".
    length = (date.fromisoformat(data["last_day"]) - date.fromisoformat(data["first_day"])).days + 1
    if len(output) != length:
        return f"{len(output)} pairs for a range of {length} days"
    # Kind 1, order and no repeats: "in date order", one pair for each day.
    if any(a >= b for a, b in zip(days, days[1:])):
        return "the days are not in date order without repeats"
    # Kind 1, bounds: days are "from first_day to last_day".
    if any(not data["first_day"] <= day <= data["last_day"] for day in days):
        return "a day lies outside first_day to last_day"
    values = [event["value"] for event in data["events"]]
    if values:
        # Kind 1, bounds: a total is a sum of some of the values.
        low, high = sum(v for v in values if v < 0), sum(v for v in values if v > 0)
        if any(not low <= total <= high for _, total in output):
            return "a total is beyond what any choice of the values adds up to"
        # Kind 2: "total is the sum of value over all events on that day". An offset is at most 14 hours, so an event written
        # with a date strictly between first_day and last_day is on a listed day, and all values are conserved.
        if all(data["first_day"] < event["at"][:10] < data["last_day"] for event in data["events"]):
            if sum(total for _, total in output) != sum(values):
                return "all events are inside the range, but the totals don't add up to their values"
    return None


def changes(data, rng):
    made = [("added", _added(data, rng)), ("rewritten", _rewritten(data, rng)), ("moved", _moved(data, rng)),
            ("other range", _other_range(data, rng))]
    return [(name, changed) for name, changed in made if changed]


def compare(name, data, output, changed, changed_output):
    # `output` may be an answer that check has not passed.
    for reason in (check(data, output), check(changed, changed_output)):
        if reason:
            return reason
    before, after = dict(output), dict(changed_output)

    if name == "added":
        # Kind 3, items added whose whole effect the spec states: "An event belongs to its calendar day in UTC", "Z, +00:00 and
        # -00:00 all mean an offset of zero", "Events on other days are ignored". All added events are written in UTC, so each
        # adds its value to the day it names, if listed, and changes nothing else.
        new = Counter((e["at"], e["value"]) for e in changed["events"])
        new.subtract(Counter((e["at"], e["value"]) for e in data["events"]))
        rise = Counter()
        for (at, value), times in new.items():
            rise[at[:10]] += value * times
        for day in before:
            if after[day] - before[day] != rise[day]:
                return f"events in UTC worth {rise[day]} were added on {day}, but its total changed by {after[day] - before[day]}"

    elif name == "rewritten":
        # Kind 3, no effect: "local time, which is UTC plus the offset", so moving the time and the offset by the same amount
        # keeps the moment. "events is in no particular order", so a new order changes nothing either.
        if before != after:
            return "the same moments, written with other offsets and in another order, gave other totals"

    elif name == "moved":
        # Kind 3, a shift and a scale: all dates move by the same number of days, so the days in the answer do too; all values
        # are multiplied by the same number, so the totals are too ("total is the sum of value").
        shift = date.fromisoformat(changed["first_day"]) - date.fromisoformat(data["first_day"])
        factor = next((c["value"] // e["value"] for e, c in zip(data["events"], changed["events"]) if e["value"]), 1)
        for day, total in output:
            moved = (date.fromisoformat(day) + shift).isoformat()
            if after.get(moved) != total * factor:
                return f"all dates moved by {shift.days} days and values times {factor}: {day} had {total}, {moved} has {after.get(moved)}"

    elif name == "other range":
        # Kind 3, a changed range: a total depends only on the events "on that day", so a day in both ranges keeps its total.
        for day in before.keys() & after.keys():
            if before[day] != after[day]:
                return f"only first_day and last_day changed, but the total of {day} went from {before[day]} to {after[day]}"
    return None


def _is_day(text):
    if type(text) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _ends(data):
    return date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])


def _room(data):
    """How much can be added to the values, in size, before a sum could reach 2^53."""
    values = [event["value"] for event in data["events"]]
    return BIG - 1 - max(sum(v for v in values if v > 0), -sum(v for v in values if v < 0))


def _added(data, rng):
    """Up to 11 more events, all written in UTC."""
    first, last = _ends(data)
    some = first + rng.randint(0, (last - first).days) * DAY
    any_time = f"{rng.randrange(24):02}:{rng.randrange(60):02}:{rng.randrange(60):02}"
    places = [(first, "00:00:00"), (last, "23:59:59"), (first - DAY, "23:59:59"), (last + DAY, "00:00:00"),
              (last, "00:00:00"), (first, "23:59:59"), (some, any_time), (some, rng.choice(["00:00:00", "23:59:59"])),
              (first + rng.choice([-366, -365, 365, 366]) * DAY, any_time)]
    places = [(day, time) for day, time in places if LOWEST <= day <= HIGHEST]
    size = min(10**6, _room(data) // 20)
    space = 100 - len(data["events"])
    if size < 1 or space < 1:
        return None
    new = [{"at": f"{day.isoformat()}T{time}{rng.choice(['Z', 'Z', '+00:00', '-00:00'])}",
            "value": rng.choice([-1, 1]) * rng.randint(1, size)} for day, time in places]
    new += [dict(event) for event in new if event["at"][:10] == some.isoformat()][:2]
    if len(new) > space:
        new = rng.sample(new, space)
    events = [dict(event) for event in data["events"]]
    for event in new:
        events.insert(rng.randint(0, len(events)), event)
    return {**data, "events": events}


def _rewritten(data, rng):
    """The same moments with other offsets, in another order."""
    if not data["events"]:
        return None
    events = []
    for event in data["events"]:
        local, zone = datetime.fromisoformat(event["at"][:19]), event["at"][19:]
        offset = 0 if zone == "Z" else (int(zone[1:3]) * 60 + int(zone[4:])) * (-1 if zone[0] == "-" else 1)
        options = []
        for new in [*OFFSETS, rng.randint(-840, 840)]:
            moved = local + timedelta(minutes=new - offset)
            if new != offset and LOWEST <= moved.date() <= HIGHEST:
                options.append((moved, new))
        other_date = [option for option in options if option[0].date() != local.date()]
        if other_date and rng.random() < 0.6:
            options = other_date
        if not options:
            events.append(dict(event))
            continue
        moved, new = rng.choice(options)
        sign = "-" if new < 0 else "+"
        zone = rng.choice(["Z", "+00:00", "-00:00"]) if new == 0 else f"{sign}{abs(new) // 60:02}:{abs(new) % 60:02}"
        events.append({"at": moved.isoformat() + zone, "value": event["value"]})
    rng.shuffle(events)
    return {**data, "events": events}


def _moved(data, rng):
    """All dates moved by the same number of days, all values times the same number."""
    first, last = _ends(data)
    dates = [first, last, *(date.fromisoformat(event["at"][:10]) for event in data["events"])]
    lowest, highest = (LOWEST - min(dates)).days, (HIGHEST - max(dates)).days
    shifts = [(place - first).days - rng.randint(0, (last - first).days) for place in PLACES]
    shifts = [shift for shift in shifts if shift and lowest <= shift <= highest]
    shift = rng.choice(shifts) if shifts else rng.randint(lowest, highest)
    used = BIG - 1 - _room(data)
    factor = rng.choice([factor for factor in (-1, -1, 2, -3) if used * abs(factor) < BIG])

    def move(text):
        return (date.fromisoformat(text[:10]) + shift * DAY).isoformat() + text[10:]

    return {"events": [{"at": move(event["at"]), "value": event["value"] * factor} for event in data["events"]],
            "first_day": move(data["first_day"]), "last_day": move(data["last_day"])}


def _other_range(data, rng):
    """The same events, with a longer range or a part of the range."""
    first, last = _ends(data)
    days = (last - first).days + 1
    if days > 1 and (rng.random() < 0.5 or days > 396):
        cut = rng.randint(0, min(2, days - 1))
        first, last = first + cut * DAY, last - rng.randint(0 if cut else 1, min(2, days - 1 - cut) if cut else 1) * DAY
    else:
        first, last = max(LOWEST, first - rng.randint(1, 2) * DAY), min(HIGHEST, last + rng.randint(1, 2) * DAY)
    return {**data, "first_day": first.isoformat(), "last_day": last.isoformat()}
