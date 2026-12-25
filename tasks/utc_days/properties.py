"""What must hold for any right answer. The number before each property is its kind in the brief."""
from datetime import date, datetime, timedelta

LOW, HIGH = date(1900, 1, 1), date(2100, 12, 31)
LIMIT = 2**53
ONE = timedelta(days=1)


def _range(data):
    return date.fromisoformat(data["first_day"]), date.fromisoformat(data["last_day"])


def check(data, output):
    first, last = _range(data)
    # 1, "a list of pairs [day, total]": shape and types.
    if type(output) is not list or not all(
            type(p) is list and len(p) == 2 and type(p[0]) is str and type(p[1]) is int for p in output):
        return "not a list of [string, integer] pairs"
    # 1, "one for every calendar day from first_day to last_day": length.
    if len(output) != (last - first).days + 1:
        return "not one entry per day"
    # 1, "in date order": dates in their written form, ascending without repeats, inside the range.
    days = [p[0] for p in output]
    if any(date.fromisoformat(day).isoformat() != day for day in days):
        return "a day is not written YYYY-MM-DD"
    if any(a >= b for a, b in zip(days, days[1:])):
        return "the days are not ascending"
    if days[0] < data["first_day"] or days[-1] > data["last_day"]:
        return "a day outside the range"
    # 2, "the sum of value over all events": no value is lost or added. Only where no event is near an end of the range:
    # an offset moves an event by a day at most.
    inside = outside = 0
    for event in data["events"]:
        day = date.fromisoformat(event["at"][:10])
        if first < day < last:
            inside += event["value"]
        elif first - ONE <= day <= last + ONE:
            outside += 1
    if not outside and sum(p[1] for p in output) != inside:
        return "the totals don't add up to the values"
    return None


def _split(at):
    """(local time, offset in minutes)"""
    zone = at[19:]
    minutes = 0 if zone == "Z" else (int(zone[1:3]) * 60 + int(zone[4:6])) * (-1 if zone[0] == "-" else 1)
    return datetime.fromisoformat(at[:19]), minutes


def _rewritten(event, rng):
    """The same moment under another offset. A time already in UTC first moves to another time of the same day."""
    local, minutes = _split(event["at"])
    if minutes == 0:
        local = datetime(local.year, local.month, local.day) + timedelta(
            seconds=rng.choice([0, 86399, rng.randrange(86400)]))
    new = rng.choice([0, rng.randint(-840, 840), rng.randint(-840, 840), rng.randint(-13, 13) * 60 + 30])
    moved = local + timedelta(minutes=new - minutes)
    if not LOW <= moved.date() <= HIGH:
        new, moved = minutes, local
    zone = rng.choice(["Z", "+00:00", "-00:00"]) if new == 0 else \
        f"{'-' if new < 0 else '+'}{abs(new) // 60:02}:{abs(new) % 60:02}"
    return {"at": moved.isoformat() + zone, "value": event["value"]}


def changes(data, rng):
    first, last = _range(data)
    found = []
    events = []
    for event in data["events"]:
        event = _rewritten(event, rng)
        if len(data["events"]) <= 50 and abs(event["value"]) > 1 and rng.random() < 0.3:
            part = event["value"] // 2
            events.append({"at": event["at"], "value": part})
            event = {"at": event["at"], "value": event["value"] - part}
        events.append(event)
    rng.shuffle(events)
    found.append(("same moments", {**data, "events": events}))

    days = [date.fromisoformat(event["at"][:10]) for event in data["events"]] + [first, last]
    shift = timedelta(days=rng.randint((LOW - min(days)).days, (HIGH - max(days)).days))
    if rng.random() < 0.5:
        shift = max(LOW - min(days), min(HIGH - max(days), timedelta(days=rng.randint(-40, 40))))
    size = sum(abs(event["value"]) for event in data["events"])
    factor = rng.choice([f for f in (-1, 2, -3, 5, 10) if size * abs(f) < LIMIT])
    found.append((f"moved and multiplied by {factor}", {
        "events": [{"at": (datetime.fromisoformat(event["at"][:19]) + shift).isoformat() + event["at"][19:],
                    "value": event["value"] * factor} for event in data["events"]],
        "first_day": (first + shift).isoformat(), "last_day": (last + shift).isoformat()}))

    low, high = max(LOW, first - rng.randint(0, 3) * ONE), min(HIGH, last + rng.randint(0, 3) * ONE)
    if (high - low).days >= 400:
        low, high = first, last
    added = []
    for _ in range(min(8, 100 - len(data["events"]))):
        day = min(HIGH, max(LOW, rng.choice([first, last, first - ONE, last + ONE,
                                            first + rng.randint(0, (last - first).days) * ONE])))
        clock = rng.choice(["00:00:00", "23:59:59", "12:00:00"])
        value = rng.randint(-1000, 1000)
        if size + 8000 < LIMIT:
            added.append({"at": f"{day}T{clock}Z", "value": value})
    found.append(("wider, with events added", {
        "events": data["events"] + added, "first_day": low.isoformat(), "last_day": high.isoformat()}))
    return found


def compare(name, data, output, changed, changed_output):
    if name == "same moments":
        # 3, "an event belongs to its calendar day in UTC" and "local time is UTC plus the offset": writing the same
        # moment with another offset, moving a UTC time inside its day, splitting a value and another order do nothing.
        return None if output == changed_output else "the same moments written differently give other totals"
    if name.startswith("moved"):
        # 3: all dates move by the same number of days, and the totals are multiplied like the values.
        factor = int(name.split()[-1])
        shift = _range(changed)[0] - _range(data)[0]
        for (day, total), (new_day, new_total) in zip(output, changed_output):
            if date.fromisoformat(day) + shift != date.fromisoformat(new_day) or total * factor != new_total:
                return "moving all dates and multiplying all values did not move and multiply the totals"
        return None
    # 3, "events on other days are ignored": a wider range changes no day it already had, and an event added in UTC adds
    # its value to the day written on it and to no other.
    added = {}
    for event in changed["events"][len(data["events"]):]:
        day = event["at"][:10]
        added[day] = added.get(day, 0) + event["value"]
    new = {day: total for day, total in changed_output}
    for day, total in output:
        if new.get(day) != total + added.get(day, 0):
            return f"{day}: widening the range and adding events changed its total by a wrong amount"
    return None
