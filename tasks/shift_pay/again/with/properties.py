"""Properties of a right answer to spec.md, without a reference answer. Kinds: 1 facts, 2 totals, 3 effects of a change."""
import copy
from datetime import date, datetime, timedelta

KEYS = {"week", "employee", "paid_minutes", "overtime_minutes", "pay"}
FORM = "%Y-%m-%dT%H:%MZ"
MINUTE, DAY, WEEK = timedelta(minutes=1), timedelta(days=1), timedelta(days=7)


def check(data, output):
    """Why `output` can't be right, or None."""
    rules = data["rules"]
    # Kind 1 (Output): the shape of the list and of its entries.
    if type(output) is not list:
        return "not a list"
    for entry in output:
        if type(entry) is not dict or set(entry) != KEYS:
            return "an entry without exactly the five keys"
        if type(entry["week"]) is not str or type(entry["employee"]) is not str:
            return "week or employee is not a string"
        for name in ("paid_minutes", "overtime_minutes", "pay"):
            if type(entry[name]) not in (int, float) or entry[name] != int(entry[name]):
                return f"{name} is not a whole number"
        # Kind 1 (Site time): a week is named by the date of a Sunday.
        week = date.fromisoformat(entry["week"])
        if week.isoformat() != entry["week"] or week.isoweekday() != 7:
            return "week is not a Sunday written YYYY-MM-DD"

    # Kind 1 (Output): ordered by week and then employee, one entry for each pair.
    order = [(entry["week"], entry["employee"]) for entry in output]
    if any(a >= b for a, b in zip(order, order[1:])):
        return "the entries are out of order or repeated"

    # Kind 1 (Output): the employees named are those with a shift.
    if {entry["employee"] for entry in output} != {shift["employee"] for shift in data["shifts"]}:
        return "the employees are not those with shifts"

    spans = {}
    for name, start, end in _site_shifts(data):
        spans.setdefault(name, []).append((start, end))
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    highest = max(rules["night_percent"], rules["overtime_percent"], rules["holiday_percent"])
    for entry in output:
        paid, overtime, pay = entry["paid_minutes"], entry["overtime_minutes"], entry["pay"]
        # Kind 1 (Site time): the employee has a shift that touches the week.
        begins = datetime.fromisoformat(entry["week"])
        if not any(start < begins + WEEK and end > begins for start, end in spans[entry["employee"]]):
            return "an entry for a week that no shift of the employee touches"
        # Kind 1 (Output): bounds on the minutes.
        if not 1 <= paid <= 10080 or not 0 <= overtime <= paid:
            return "paid_minutes or overtime_minutes is out of bounds"
        # Kind 1 (Overtime): an upper bound; the first weekly_limit minutes that count are not overtime.
        if overtime > max(0, paid - rules["weekly_limit"]):
            return "more overtime than paid minutes beyond the limit"
        # Kind 1 (Extras): bounds; a minute earns its base amount and at most the highest percentage on top.
        if not _cents(paid * 100, rates[entry["employee"]]) <= pay <= _cents(paid * (100 + highest), rates[entry["employee"]]):
            return "pay is outside what the paid minutes can earn"

    # Kind 2 (Breaks): clocked minutes are paid minutes or break minutes, with at most one break for each shift.
    clocked = sum((end - start) // MINUTE for ends in spans.values() for start, end in ends)
    paid = sum(entry["paid_minutes"] for entry in output)
    if not clocked - rules["break_minutes"] * len(data["shifts"]) <= paid <= clocked:
        return "the paid minutes do not add up to the clocked ones less breaks"
    return None


def changes(data, rng):
    """[(name, changed input)]; what each one does to the answer is said in `compare`."""
    made = []
    pieces = _pieces(data)
    holidays = set(data["site"]["holidays"])

    def add(name, changed):
        if changed is not None:
            made.append((name, changed))

    add("moved", _with_pieces(data, _slide(pieces, rng), rng))

    changed = copy.deepcopy(data)
    changed["rules"]["weekly_limit"] = 0
    changed["site"]["holidays"] = _whole_weeks(data, rng)
    add("weeks all overtime or all holiday", changed)

    kept = [piece for piece in pieces if piece[1].date().isoformat() not in holidays]
    if len(kept) < len(pieces):
        add("holiday work left out", _with_pieces(data, kept, rng))

    changed = copy.deepcopy(data)
    for employee in changed["employees"]:
        employee["rate"] = 6000 * rng.randint(1, 3)
    for items in (changed["employees"], changed["shifts"], changed["site"]["holidays"]):
        rng.shuffle(items)
    add("rates", changed)

    changed = copy.deepcopy(data)
    changed["rules"]["weekly_limit"] = 10080
    changed["site"]["holidays"] = []
    add("no overtime or holidays", changed)
    return made


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    rules = data["rules"]
    before = {(entry["week"], entry["employee"]): entry for entry in output}
    after = {(entry["week"], entry["employee"]): entry for entry in changed_output}
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}

    if name == "moved":
        # Kind 3 (Breaks, Site time, Extras): break minutes count towards nothing, so shifts without them and no break give
        # the same answer; so does work cut in two, or moved inside the same night or daytime of a day in the same order.
        return None if output == changed_output else "moving work inside its part of the day changed the answer"

    if name == "holiday work left out":
        # Kind 3 (Overtime): holiday minutes use up none of the limit and are never overtime, so overtime stays.
        # Kind 3 (Extras): each one took holiday_percent with it, or night_percent if that is higher. Other weeks stay.
        if not set(after) <= set(before):
            return "leaving out work added an entry"
        for key, old in before.items():
            new = after.get(key, {"paid_minutes": 0, "overtime_minutes": 0, "pay": 0})
            if new["overtime_minutes"] != old["overtime_minutes"]:
                return "leaving out holiday work changed the overtime"
            if not _holiday_in(data, key[0]) and new != old:
                return "leaving out holiday work changed a week without holidays"
            minutes, lost = old["paid_minutes"] - new["paid_minutes"], old["pay"] - new["pay"]
            low = rates[key[1]] * minutes * (100 + rules["holiday_percent"])
            high = rates[key[1]] * minutes * (100 + max(rules["holiday_percent"], rules["night_percent"]))
            if minutes < 0 or not low - 6000 <= lost * 6000 <= high + 6000:
                return "holiday work did not earn between its lowest and highest percentage"
        return None

    # Kind 3 (Breaks, Site time): the changes below touch neither shifts nor breaks, so the paid minutes stay.
    if set(before) != set(after) or any(before[key]["paid_minutes"] != after[key]["paid_minutes"] for key in before):
        return "the paid minutes changed though the shifts did not"

    if name == "rates":
        # Kind 3 (Extras, Rounding): exact pay is proportional to the rate and rounded once, half up. Every minute earns
        # whole cents at a rate of 6000 or a multiple, so nothing is rounded there. The order of the input has no meaning.
        new_rates = {employee["id"]: employee["rate"] for employee in changed["employees"]}
        for key, old in before.items():
            new = after[key]
            if new["overtime_minutes"] != old["overtime_minutes"]:
                return "other rates changed the overtime"
            old_rate, new_rate = rates[key[1]], new_rates[key[1]]
            if old["pay"] != (2 * int(new["pay"]) * old_rate + new_rate) // (2 * new_rate):
                return "pay is not proportional to the rate, rounded once"

    if name == "weeks all overtime or all holiday":
        # Kind 3 (Overtime, Extras): with the limit at 0 every minute becomes overtime, except in the weeks made all holiday,
        # where none is. Each minute then earns at least the percentage it was given.
        for key, new in after.items():
            holiday = _holiday_in(changed, key[0])
            if new["overtime_minutes"] != (0 if holiday else new["paid_minutes"]):
                return "a limit of 0 did not make all minutes overtime, or a week of holidays has overtime"
            percent = rules["holiday_percent"] if holiday else rules["overtime_percent"]
            if new["pay"] < _cents(new["paid_minutes"] * (100 + percent), rates[key[1]]):
                return "minutes earn less than the percentage they were given"

    if name == "no overtime or holidays":
        # Kind 3 (Overtime, Extras): no overtime is left. A minute earns the highest percentage that applies, so taking
        # overtime and holidays away never raises pay, and in a week without holidays costs at most overtime_percent
        # for each minute that was overtime.
        for key, new in after.items():
            old = before[key]
            if new["overtime_minutes"] != 0:
                return "overtime within a limit of a whole week"
            if new["pay"] > old["pay"]:
                return "pay rose when overtime and holidays were taken away"
            most = rates[key[1]] * old["overtime_minutes"] * rules["overtime_percent"]
            if not _holiday_in(data, key[0]) and (old["pay"] - new["pay"]) * 6000 > (most + 6000 if most else 0):
                return "taking overtime away cost more than overtime_percent"
    return None


def _cents(hundredths, rate):
    """Whole cents, half up, for minutes counted in hundredths of their base amount."""
    return (hundredths * rate + 3000) // 6000


def _offset(data):
    text = data["site"]["utc_offset"]
    return timedelta(hours=int(text[1:3]), minutes=int(text[4:])) * (-1 if text[0] == "-" else 1)


def _site_shifts(data):
    offset = _offset(data)
    return [(shift["employee"], datetime.strptime(shift["start"], FORM) + offset, datetime.strptime(shift["end"], FORM) + offset)
            for shift in data["shifts"]]


def _holiday_in(data, sunday):
    first = date.fromisoformat(sunday)
    return any(first <= date.fromisoformat(day) < first + WEEK for day in data["site"]["holidays"])


def _part(moment):
    """The start and end of the part of the day, 00:00-06:00, 06:00-22:00 or 22:00-24:00, that `moment` is in."""
    midnight = datetime(moment.year, moment.month, moment.day)
    low, high = next(part for part in ((0, 6), (6, 22), (22, 24)) if moment.hour < part[1])
    return midnight + timedelta(hours=low), midnight + timedelta(hours=high)


def _pieces(data):
    """The shifts in site time without their breaks, cut where a part of the day ends."""
    rules, pieces = data["rules"], []
    for name, start, end in sorted(_site_shifts(data)):
        if (end - start) // MINUTE > rules["break_after"]:
            end -= rules["break_minutes"] * MINUTE
        while start < end:
            stop = min(end, _part(start)[1])
            pieces.append((name, start, stop))
            start = stop
    return pieces


def _slide(pieces, rng):
    """The pieces of each employee in each part of a day, moved inside it and kept in order."""
    groups = {}
    for name, start, end in pieces:
        groups.setdefault((name, _part(start)), []).append((start, end))
    moved = []
    for (name, (low, high)), group in groups.items():
        slack = (high - low - sum((end - start for start, end in group), timedelta())) // MINUTE
        first = (group[0][0] - low) // MINUTE
        lead = rng.choice([0, slack, rng.randint(0, slack)])
        if lead == first:
            lead = slack if first < slack else 0
        at = low + lead * MINUTE
        for start, end in group:
            moved.append((name, at, at + (end - start)))
            at += end - start
    return moved


def _with_pieces(data, pieces, rng):
    """`data` with these shifts and no breaks, or None if that is not allowed."""
    offset = _offset(data)
    if len(pieces) > 100 or any(not 2000 <= (at - offset).year <= 2099 for _, *span in pieces for at in span):
        return None
    changed = copy.deepcopy(data)
    changed["rules"]["break_minutes"] = 0
    changed["shifts"] = [{"employee": name, "start": (start - offset).strftime(FORM), "end": (end - offset).strftime(FORM)}
                         for name, start, end in pieces]
    rng.shuffle(changed["shifts"])
    return changed


def _whole_weeks(data, rng):
    """All days of every other week with work, as far as they are allowed as holidays."""
    sundays = set()
    for _, start, end in _site_shifts(data):
        for day in (start.date(), (end - MINUTE).date()):
            sundays.add(day - timedelta(days=day.isoweekday() % 7))
    chosen = sorted(sundays)[rng.randint(0, 1)::2]
    chosen = [sunday for sunday in chosen if sunday.year >= 2000 and (sunday + 6 * DAY).year <= 2099][:7]
    return [(sunday + n * DAY).isoformat() for sunday in chosen for n in range(7)]
