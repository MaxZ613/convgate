"""Properties of the weekly pay. Kinds: 1 a fact or bound, 2 a conserved total, 3 the known effect of a change."""
from collections import Counter
from copy import deepcopy
from datetime import date
from fractions import Fraction

DAY, WEEK = 1440, 10080
FIRST, LAST = date(2000, 1, 1).toordinal(), date(2099, 12, 31).toordinal()
FIELDS = {"week", "employee", "paid_minutes", "overtime_minutes", "pay"}


def check(data, output):
    # Kind 1. Output: a list of objects with these five keys; a whole number may be written 5 or 5.0.
    if type(output) is not list:
        return "not a list"
    rules = data["rules"]
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    clocked, touching = _clocked(data)
    for i, entry in enumerate(output):
        if type(entry) is not dict or entry.keys() != FIELDS:
            return f"entry {i} does not have exactly the five keys"
        if type(entry["week"]) is not str or type(entry["employee"]) is not str:
            return f"entry {i}: week or employee is not a string"
        for name in ("paid_minutes", "overtime_minutes", "pay"):
            if type(entry[name]) not in (int, float) or entry[name] != entry[name] // 1:
                return f"entry {i}: {name} is not a whole number"
        week, who, paid, over = entry["week"], entry["employee"], int(entry["paid_minutes"]), int(entry["overtime_minutes"])

        # Kind 1. Output: `week` is a Sunday, and the employee has clocked time in that week.
        if (week, who) not in clocked:
            return f"entry {i}: {who} has no shift in a week that begins on Sunday {week}"
        # Kind 1. Output: only weeks with at least one paid minute. Site time: a minute belongs to the week in which it
        # is worked, so no more is paid than was clocked in that week.
        if not 1 <= paid <= clocked[week, who]:
            return f"entry {i}: {paid} paid minutes, but {clocked[week, who]} clocked in that week"
        # Kind 1. Overtime: the first weekly_limit minutes are never overtime (a bound; holidays can lower it further).
        if not 0 <= over <= max(0, paid - rules["weekly_limit"]):
            return f"entry {i}: {over} overtime minutes of {paid} paid ones"
        # Kind 1. Extras: a paid minute earns at least the plain rate and an overtime minute at least overtime_percent
        # more; none earns more than the highest percentage. One cent is left for the rounding.
        highest = max(rules["night_percent"], rules["overtime_percent"], rules["holiday_percent"])
        low = Fraction(rates[who] * (100 * paid + rules["overtime_percent"] * over), 6000)
        high = Fraction(rates[who] * (100 + highest) * paid, 6000)
        if not low - 1 < entry["pay"] < high + 1:
            return f"entry {i}: pay is not between {float(low)} and {float(high)}"

    # Kind 1. Output: one entry for each employee and week, ordered by week and then by id.
    keys = [(entry["week"], entry["employee"]) for entry in output]
    if any(one >= other for one, other in zip(keys, keys[1:])):
        return "entries are repeated or out of order"
    # Kind 1. Breaks: a shift has at most one break, and no break is over 60 minutes, so at most that much is unpaid.
    paid = {(entry["week"], entry["employee"]): entry["paid_minutes"] for entry in output}
    for key, minutes in clocked.items():
        if paid.get(key, 0) < minutes - 60 * touching[key]:
            return f"{key[1]} clocked {minutes} minutes in the week {key[0]}, but {paid.get(key, 0)} are paid"
    return None


def changes(data, rng):
    made = [_rewritten(data, rng), _all_extra(data, rng), _more_work(data, rng)]
    return [change for change in made if change]


def compare(name, data, output, changed, changed_output):
    before = {(entry["week"], entry["employee"]): entry for entry in output}
    after = {(entry["week"], entry["employee"]): entry for entry in changed_output}
    if name.startswith("rewritten"):
        return _compare_rewritten(int(name.split()[1]), before, after)
    if name == "all extra":
        return _compare_all_extra(changed, before, after)
    return _compare_more_work(data, changed, before, after)


def _rewritten(data, rng):
    """The same work written differently."""
    changed = deepcopy(data)
    after, unpaid = data["rules"]["break_after"], data["rules"]["break_minutes"]
    offset = _offset(data)

    # A shift with a break becomes its paid part, and paid parts become touching shifts, none longer than break_after.
    spans, room = [], 100 - len(data["shifts"])
    for shift in rng.sample(data["shifts"], len(data["shifts"])):
        start, end = _minute(shift["start"]) + offset, _minute(shift["end"]) + offset
        stop = end - unpaid if end - start > after else end
        points = {day * DAY for day in range(start // DAY, stop // DAY + 1)}
        if rng.random() < 0.5:
            points |= {day * DAY + clock for day in range(start // DAY, stop // DAY + 1) for clock in (360, 1320)}
        points.add(rng.randint(start, stop))
        pieces = _pieces(start, stop, points, after)
        if len(pieces) - 1 > room:
            pieces = _pieces(start, stop, (), after)
        if len(pieces) - 1 > room:
            pieces = [(start, end)]
        room -= len(pieces) - 1
        spans += [(shift["employee"], *piece) for piece in pieces]

    # Holidays on which nobody has a paid minute.
    worked = _worked_days(data)
    near = sorted({day + step for day in worked for step in (-1, 1)} - worked)
    listed = {date.fromisoformat(day).toordinal() for day in data["site"]["holidays"]}
    near = [day for day in near if FIRST <= day <= LAST and day not in listed]
    idle = rng.sample(near, min(len(near), 50 - len(listed), 4))
    holidays = sorted(listed) + idle

    # Another offset with the clock times moved to match, and everything some whole weeks later or earlier.
    weeks, new = 0, offset
    for _ in range(20):
        try_weeks = rng.choice([rng.randint(-60, 60), rng.randint(-1500, 1500)])
        try_offset = rng.choice([-30, -210, -570, -720, 840, 345, 0, rng.randint(-720, 840)])
        move = try_weeks * WEEK
        times = [at + move - try_offset for _, *span in spans for at in span]
        days = [day + 7 * try_weeks for day in holidays]
        if all(FIRST <= at // DAY <= LAST for at in times) and all(FIRST <= day <= LAST for day in days):
            weeks, new = try_weeks, try_offset
            break
    move = weeks * WEEK - new
    changed["site"]["utc_offset"] = f"{'-' if new < 0 else '+'}{abs(new) // 60:02}:{abs(new) % 60:02}"
    changed["site"]["holidays"] = [_date(day + 7 * weeks) for day in holidays]
    changed["shifts"] = [{"employee": who, "start": _write(start + move), "end": _write(end + move)}
                         for who, start, end in spans]

    # An employee without shifts.
    ids = {employee["id"] for employee in data["employees"]}
    if len(ids) < 20:
        name = next(name for name in (f"m{n}" for n in range(21)) if name not in ids)
        changed["employees"].append({"id": name, "rate": 1234})
    for part in (changed["site"]["holidays"], changed["shifts"], changed["employees"]):
        rng.shuffle(part)
    return f"rewritten {weeks} weeks later", changed


def _compare_rewritten(weeks, before, after):
    # Kind 3, no effect. Input: shifts, holidays and employees come in no particular order; an employee may have no shifts.
    # Kind 3, no effect. Site time: UTC plus the offset, so another offset with times moved against it is the same work.
    # Kind 3, no effect. Breaks: break minutes count towards nothing, so a shift may end where its break begins. Shifts
    # that touch are still separate shifts, and one of break_after minutes or less has no break.
    # Kind 3, no effect. Site time: each minute counts where it is worked, so cutting paid time into more shifts is the same.
    # Kind 3, no effect. Extras, Overtime: a holiday on which nobody has a paid minute touches no minute.
    # Kind 3, a shift. Site time: everything whole weeks later moves only the name of the week.
    moved = {(_date(date.fromisoformat(week).toordinal() + 7 * weeks), who): entry for (week, who), entry in before.items()}
    if moved.keys() != after.keys():
        return "the same work written differently has other weeks or employees"
    for key, entry in moved.items():
        for name in ("paid_minutes", "overtime_minutes", "pay"):
            if entry[name] != after[key][name]:
                return f"the same work written differently: {name} of {key} goes from {entry[name]} to {after[key][name]}"
    return None


def _all_extra(data, rng):
    """Every paid minute becomes either holiday work or overtime, both at 200 percent."""
    if not data["shifts"]:
        return None
    changed = deepcopy(data)
    changed["rules"].update(weekly_limit=0, overtime_percent=200, holiday_percent=200, night_percent=rng.randint(1, 200))
    sundays = sorted({day - day % 7 for day in _worked_days(data)})
    whole = [day for day in sundays if FIRST <= day and day + 6 <= LAST]
    chosen = rng.sample(whole, min(7, rng.randint(0, len(whole))))
    changed["site"]["holidays"] = [_date(sunday + n) for sunday in chosen for n in range(7)]
    rng.shuffle(changed["site"]["holidays"])
    for employee in changed["employees"]:
        employee["rate"] = 20 * rng.randint(50, 400) + 10
    return "all extra", changed


def _compare_all_extra(changed, before, after):
    # Kind 3. Breaks: the limit, the holidays, the percentages and the rates don't change which minutes are paid.
    if before.keys() != after.keys():
        return "other weeks or employees after a change of limit, holidays, percentages and rates"
    holidays = set(changed["site"]["holidays"])
    rates = {employee["id"]: employee["rate"] for employee in changed["employees"]}
    for (week, who), entry in after.items():
        paid, over = entry["paid_minutes"], entry["overtime_minutes"]
        if paid != before[week, who]["paid_minutes"]:
            return f"paid minutes of {who} in {week} change with limit, holidays, percentages and rates"
        # Kind 3. Overtime: with the limit set to 0 all paid minutes are overtime; in a week made all holidays none is.
        if over != (0 if week in holidays else paid):
            return f"{over} of {paid} minutes of {who} in {week} are overtime, with limit 0 and holidays all week or not at all"
        # Kind 3. Extras, Rounding: every minute now earns the highest percentage, 200, once; a half cent is rounded up.
        if entry["pay"] != (int(paid) * rates[who] * 300 + 3000) // 6000:
            return f"pay of {who} in {week} is not {paid} minutes at 200 percent extra"
    return None


def _more_work(data, rng):
    """Employees get one short shift more in a week: after all their work of that week, or on a holiday."""
    offset, room = _offset(data), 100 - len(data["shifts"])
    changed = deepcopy(data)
    busy = {}
    for shift in data["shifts"]:
        busy.setdefault(shift["employee"], []).append((_minute(shift["start"]) + offset, _minute(shift["end"]) + offset))
    worked = _worked_days(data)
    holidays = {date.fromisoformat(day).toordinal() for day in data["site"]["holidays"]}
    pairs = sorted({(day - day % 7, who) for who, spans in busy.items()
                    for start, end in spans for day in (start // DAY, (end - 1) // DAY)})

    # At most one date a week on which nobody has a paid minute becomes a holiday.
    for sunday in sorted({sunday for sunday, _ in pairs}):
        free = [day for day in range(sunday, sunday + 7) if day not in worked | holidays and FIRST <= day <= LAST]
        if free and len(holidays) < 50 and rng.random() < 0.6:
            holidays.add(rng.choice(free))
    changed["site"]["holidays"] += [_date(day) for day in sorted(holidays)
                                    if _date(day) not in data["site"]["holidays"]]

    added = 0
    for sunday, who in rng.sample(pairs, len(pairs)):
        if added == room:
            break
        length = rng.choice([1, 60, rng.randint(2, 59), rng.randint(20, 60)])
        begins = [0, 360 - length, 360, 720, 1320 - length, 1320, DAY - length]
        week_end = (sunday + 7) * DAY
        last = max(min(end, week_end) for start, end in busy[who] if start < week_end and end > sunday * DAY)
        on_holiday, at_end = [], []
        for day in range(sunday, sunday + 7):
            for begin in begins:
                start = day * DAY + begin
                end = start + length
                if any(start < other_end and other_start < end for other_start, other_end in busy[who]):
                    continue
                if not (FIRST <= (start - offset) // DAY and (end - offset) // DAY <= LAST):
                    continue
                if day in holidays:
                    on_holiday.append((start, end))
                elif start >= last:
                    at_end.append((start, end))
        choices = [slots for slots in (on_holiday, at_end) if slots]
        if not choices:
            continue
        start, end = rng.choice(rng.choice(choices))
        # Kept, so that a shift added in the next week can't overlap this one.
        busy[who].append((start, end))
        changed["shifts"].append({"employee": who, "start": _write(start - offset), "end": _write(end - offset)})
        added += 1
    if not added:
        return None
    rng.shuffle(changed["shifts"])
    return "more work", changed


def _compare_more_work(data, changed, before, after):
    rules, offset = changed["rules"], _offset(changed)
    rates = {employee["id"]: employee["rate"] for employee in changed["employees"]}
    holidays = {date.fromisoformat(day).toordinal() for day in changed["site"]["holidays"]}
    extra = Counter(map(_key, changed["shifts"])) - Counter(map(_key, data["shifts"]))
    grown = {}
    for who, start, end in extra:
        start, end = _minute(start) + offset, _minute(end) + offset
        day, clock = divmod(start, DAY)
        grown[_date(day - day % 7), who] = (end - start, day in holidays, clock < 360 or clock >= 1320)

    # Kind 3. Output: entries come only from paid minutes, so the added shifts can only add entries for themselves.
    if after.keys() != before.keys() | grown.keys():
        return "added shifts change which weeks and employees are listed"
    none = {"paid_minutes": 0, "overtime_minutes": 0, "pay": 0}
    for key, now in after.items():
        was = before.get(key, none)
        # Kind 3, no effect. Overtime: each employee and week stands alone; a new holiday without work touches no minute.
        if key not in grown:
            if any(was[name] != now[name] for name in none):
                return f"the entry of {key} changes with a shift of another employee or week"
            continue
        length, holiday, night = grown[key]
        # Kind 3. Breaks: a shift of at most 60 minutes has no break, so all its minutes are paid.
        if now["paid_minutes"] != was["paid_minutes"] + length:
            return f"{length} more minutes for {key} take paid minutes from {was['paid_minutes']} to {now['paid_minutes']}"
        more = now["overtime_minutes"] - was["overtime_minutes"]
        # Kind 3. Overtime: work on a holiday uses up none of the limit and is never overtime.
        if holiday and more != 0:
            return f"work added on a holiday changes the overtime of {key} by {more}"
        # Kind 3. Overtime: minutes added after all others are all overtime once there is overtime.
        if not holiday and was["overtime_minutes"] > 0 and more != length:
            return f"{length} minutes added at the end of {key}, which has overtime, add {more} minutes of overtime"
        # Kind 3. Overtime: added minutes leave the others as they were, so overtime grows by 0 to all of them.
        if not 0 <= more <= length:
            return f"{length} minutes added to {key} add {more} minutes of overtime"
        # Kind 3. Extras: the added minutes earn their own rate with the highest percentage that applies (night from 22:00
        # to 06:00), the others what they earned before. Rounding both amounts leaves less than a cent.
        plain = rules["night_percent"] if night else 0
        if holiday:
            hundredths = length * (100 + max(plain, rules["holiday_percent"]))
        else:
            hundredths = length * (100 + plain) + more * (max(plain, rules["overtime_percent"]) - plain)
        gain = Fraction(hundredths * rates[key[1]], 6000)
        if not abs(int(now["pay"]) - int(was["pay"]) - gain) < 1:
            return f"{length} added minutes raise the pay of {key} from {was['pay']} to {now['pay']}, not by {float(gain)}"
    return None


def _pieces(start, stop, points, longest):
    """[start, stop) cut at the points, and wherever a piece would be longer than `longest`."""
    pieces, at = [], start
    for point in [*sorted(point for point in points if start < point < stop), stop]:
        while at < point:
            upto = min(point, at + longest)
            pieces.append((at, upto))
            at = upto
    return pieces


def _clocked(data):
    """{(week, employee): minutes between start and end in that week}, and how many shifts they come from."""
    offset, minutes, touching = _offset(data), Counter(), Counter()
    for shift in data["shifts"]:
        start, end = _minute(shift["start"]) + offset, _minute(shift["end"]) + offset
        while start < end:
            sunday = start // DAY - start // DAY % 7
            stop = min(end, (sunday + 7) * DAY)
            minutes[_date(sunday), shift["employee"]] += stop - start
            touching[_date(sunday), shift["employee"]] += 1
            start = stop
    return minutes, touching


def _worked_days(data):
    """The site's days, as numbers, with a paid minute of anyone."""
    offset, rules, days = _offset(data), data["rules"], set()
    for shift in data["shifts"]:
        start, end = _minute(shift["start"]) + offset, _minute(shift["end"]) + offset
        if end - start > rules["break_after"]:
            end -= rules["break_minutes"]
        days.update(range(start // DAY, (end - 1) // DAY + 1))
    return days


def _key(shift):
    return shift["employee"], shift["start"], shift["end"]


def _offset(data):
    text = data["site"]["utc_offset"]
    return (int(text[1:3]) * 60 + int(text[4:])) * (-1 if text[0] == "-" else 1)


def _minute(text):
    return date.fromisoformat(text[:10]).toordinal() * DAY + int(text[11:13]) * 60 + int(text[14:16])


def _write(minute):
    day, clock = divmod(minute, DAY)
    return f"{_date(day)}T{clock // 60:02}:{clock % 60:02}Z"


def _date(day):
    return date.fromordinal(day).isoformat()
