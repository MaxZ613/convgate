"""What must hold for every right answer. The kinds are those of BRIEF.md: 1 facts, 2 totals, 3 known changes."""
import copy
from datetime import date, datetime, timedelta

SUNDAY = datetime(2000, 1, 2)  # minute 0 of all times below
DAY, WEEK = 1440, 10080
FIRST = (datetime(2000, 1, 1) - SUNDAY) // timedelta(minutes=1)
LAST = (datetime(2099, 12, 31, 23, 59) - SUNDAY) // timedelta(minutes=1)
KEYS = {"week", "employee", "paid_minutes", "overtime_minutes", "pay"}


def check(data, output):
    # Kind 1. Output: a list of objects with these five keys.
    if type(output) is not list:
        return "not a list"
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    rules = data["rules"]
    highest = max(rules["night_percent"], rules["overtime_percent"], rules["holiday_percent"])
    clocked = _clocked(data)
    before = None
    for entry in output:
        if type(entry) is not dict or entry.keys() != KEYS:
            return "an entry without exactly the five keys"
        for name in ("paid_minutes", "overtime_minutes", "pay"):
            if type(entry[name]) not in (int, float) or entry[name] != int(entry[name]):
                return f"{name} is not a whole number"
        # Kind 1. Output: `week` is the date of a Sunday, `employee` is one of the input.
        if type(entry["week"]) is not str or type(entry["employee"]) is not str:
            return "week or employee is not a string"
        sunday = date.fromisoformat(entry["week"])
        if sunday.isoformat() != entry["week"] or sunday.isoweekday() != 7:
            return "week is not the date of a Sunday"
        if entry["employee"] not in rates:
            return "an employee who is not in the input"
        # Kind 1. Output: ordered by week, then employee, with one entry for each pair.
        key = (entry["week"], entry["employee"])
        if before is not None and key <= before:
            return "entries out of order or repeated"
        before = key
        paid, overtime, pay = entry["paid_minutes"], entry["overtime_minutes"], entry["pay"]
        # Kind 1. Output: an entry has at least one paid minute. Overtime minutes are some of the paid minutes.
        if paid < 1 or not 0 <= overtime <= paid:
            return "minutes out of bounds"
        # Kind 1. Overtime: at least `weekly_limit` paid minutes of the week come before any overtime.
        if overtime > 0 and paid - overtime < rules["weekly_limit"]:
            return "overtime before the limit is used up"
        # Kind 1. Breaks: only minutes of a shift are paid, so no more than were clocked in that week.
        if paid > clocked.get(((sunday - SUNDAY.date()).days // 7, entry["employee"]), 0):
            return "more paid minutes than were clocked in the week"
        # Kind 1. Extras: a paid minute earns at least the plain rate and at most the highest percentage on top.
        rate = rates[entry["employee"]]
        if not 100 * rate * paid - 3000 <= 6000 * pay <= (100 + highest) * rate * paid + 3000:
            return "pay out of bounds"
    # Kind 2. Breaks: an employee's clocked minutes are paid, but for at most one break of `break_minutes` in each shift.
    for name in rates:
        spans = [span for owner, *span in _spans(data) if owner == name]
        total = sum(end - start for start, end in spans)
        paid = sum(entry["paid_minutes"] for entry in output if entry["employee"] == name)
        if not total - len(spans) * rules["break_minutes"] <= paid <= total:
            return "paid minutes and breaks do not add up to the clocked minutes"
    return None


def changes(data, rng):
    made = [("rewritten", _rewritten(data, rng)), ("minutes added", _minutes_added(data, rng))]
    others = [("rates", _rates), ("rates", _rates), ("limit", _limit), ("limit", _limit), ("kept", _kept),
              ("holiday work", _holiday_work), ("holiday work", _holiday_work), ("all holidays", _all_holidays)]
    rng.shuffle(others)
    names = set()
    for name, change in others:
        if len(names) < 2 and name not in names:
            changed = change(data, rng)
            if changed is not None:
                names.add(name)
                made.append((name, changed))
    return [(name, changed) for name, changed in made if changed is not None]


def compare(name, data, output, changed, changed_output):
    return COMPARE[name](data, _entries(output), changed, _entries(changed_output))


# "rewritten". Kind 3: the same work written in another way, so the same answer.
# Input: shifts, employees and holidays are in no particular order. Overlaps: shifts that touch are still two shifts.
# Site time: UTC and offset moved against each other give the same site time. Whole weeks later, only `week` moves.
# Breaks: the break is the end of a shift longer than `break_after`, and counts towards nothing, so it can be left out of
# the shift when `break_minutes` becomes 0. Without breaks a shift can be cut in two.
# Extras: a holiday without a paid minute has no effect.

def _rewritten(data, rng):
    changed = copy.deepcopy(data)
    after, pause = data["rules"]["break_after"], data["rules"]["break_minutes"]
    spans = [(name, start, end - pause if end - start > after else end) for name, start, end in _spans(data)]
    changed["rules"]["break_minutes"] = 0
    changed["rules"]["break_after"] = rng.randint(60, 1440)
    room = 100 - len(spans)
    pieces = []
    for name, start, end in spans:
        cuts = set()
        if end - start > 1 and rng.random() < 0.7:
            cuts = {rng.randint(start + 1, end - 1) for _ in range(min(room, rng.choice([1, 1, 2, 4])))}
        room -= len(cuts)
        points = [start, *sorted(cuts), end]
        pieces += [(name, *pair) for pair in zip(points, points[1:])]
    rng.shuffle(pieces)
    rng.shuffle(changed["employees"])

    holidays = _holidays(data)
    worked = {day for _, start, end in spans for day in range(start // DAY, (end - 1) // DAY + 1)}
    free = sorted({day + step for day in worked for step in (-1, 1)} - worked - holidays)
    holidays = [*holidays, *rng.sample(free, min(len(free), 50 - len(holidays), 2))]
    rng.shuffle(holidays)

    old = _offset(data)
    for attempt in range(20):
        new = rng.choice([-720, -570, -210, -30, 0, 345, 840, rng.randint(-720, 840)]) if attempt < 15 else old
        weeks = rng.choice([0, 1, 5, 26, 52, 53, -1, -9, -52]) if attempt < 19 else 0
        moved = [(name, start + weeks * WEEK, end + weeks * WEEK) for name, start, end in pieces]
        days = [day + weeks * 7 for day in holidays]
        if attempt == 19:
            days = [day for day in days if _allowed_day(day)]
        if all(_allowed_day(day) for day in days) and _allowed(moved, new):
            break
    changed["site"] = {"utc_offset": _write_offset(new), "holidays": [_date(day) for day in days]}
    changed["shifts"] = [_shift(*span, new) for span in moved]
    return changed


def _compare_rewritten(data, old, changed, new):
    # The first minute of the first shift tells how many weeks later the work is.
    if not data["shifts"]:
        return "an answer without work" if new or old else None
    weeks = (min(start for _, start, _ in _spans(changed)) - min(start for _, start, _ in _spans(data))) // WEEK
    if {(week + weeks, name): entry for (week, name), entry in old.items()} != new:
        return "the same work written in another way has another answer"
    return None


# "rates". Kind 3, a scale. Extras and Rounding: exact pay is proportional to `rate`, and is rounded once, half a cent up.
# At a rate that is a multiple of 6000 the exact pay is a whole number of cents. Minutes do not depend on the rate.

def _rates(data, rng):
    if not data["shifts"]:
        return None
    changed = copy.deepcopy(data)
    for employee in changed["employees"]:
        employee["rate"] = rng.choice([rate for rate in (6000, 12000, 18000) if rate != employee["rate"]])
    return changed


def _compare_rates(data, old, changed, new):
    before = {employee["id"]: employee["rate"] for employee in data["employees"]}
    after = {employee["id"]: employee["rate"] for employee in changed["employees"]}
    if old.keys() != new.keys():
        return "other rates give other entries"
    for key, (paid, overtime, pay) in old.items():
        if new[key][:2] != (paid, overtime):
            return "other rates give other minutes"
        rate, scaled = before[key[1]], after[key[1]]
        if pay != (2 * new[key][2] * rate + scaled) // (2 * scaled):
            return "pay is not proportional to the rate"
    return None


# "minutes added". Kind 3: one-minute shifts are added, at most one to a week of an employee, and later than all other work
# of that employee in that week. All other minutes stay as they were.
# Breaks: a shift of one minute has no break. Site time: the minute belongs to the week in which it is worked.
# Overtime: the minutes after the first `weekly_limit` are overtime, never those on a holiday.
# Extras: the minute earns the highest of the percentages that apply to it. A holiday without a paid minute has no effect.

def _minutes_added(data, rng):
    changed = copy.deepcopy(data)
    spans, offset, holidays = _spans(data), _offset(data), _holidays(data)
    room = 100 - len(spans)
    if room == 0:
        return None
    worked = {day for _, start, end in spans for day in range(start // DAY, (end - 1) // DAY + 1)}
    base = min((start // WEEK for _, start, _ in spans), default=min(holidays, default=8400) // 7)
    if len(holidays) < 50 and rng.random() < 0.5:
        day = (base + rng.randint(-3, 5)) * 7 + rng.randint(0, 6)
        if day not in worked and day not in holidays and _allowed_day(day):
            holidays.add(day)
            changed["site"]["holidays"].append(_date(day))
    added = []

    last = {}
    for name, start, end in spans:
        for week in range(start // WEEK, (end - 1) // WEEK + 1):
            last[week, name] = max(last.get((week, name), end), end)
    keys = sorted(last)
    rng.shuffle(keys)
    for week, name in keys[:min(4, (room + 1) // 2)]:
        begin, end = max(last[week, name], week * WEEK), (week + 1) * WEEK
        points = [begin, begin, end - 1] + [
            day * DAY + clock for day in range(week * 7, week * 7 + 7) for clock in (0, 359, 360, 1319, 1320, 1439)]
        points = [point for point in points if begin <= point < end]
        if points:
            added.append((name, rng.choice(points)))

    if len(data["employees"]) < 20:
        names = {employee["id"] for employee in data["employees"]}
        name = rng.choice([text for text in ("0", "5x", "a0", "m", "zz", *(f"new{n}" for n in range(20))) if text not in names])
        changed["employees"].insert(rng.randint(0, len(names)), {"id": name, "rate": 6000 * rng.randint(1, 3)})
        points = [week * WEEK + point for week in range(base - 4, base + 6)
                  for point in (0, WEEK - 1, *(rng.randint(0, 6) * DAY + clock for clock in (359, 360, 1319, 1320)))]
        near = [day * DAY + clock for day in holidays for clock in (-1, 0, 359, 720, 1320, 1439, 1440)]
        rng.shuffle(points)
        rng.shuffle(near)
        weeks = set()
        for point in near[:3] + points:
            if point // WEEK not in weeks and len(weeks) < min(8, room - len(added)):
                weeks.add(point // WEEK)
                added.append((name, point))
    added = [(name, point, point + 1) for name, point in added if _allowed([(name, point, point + 1)], offset)]
    if not added:
        return None
    changed["shifts"] += [_shift(*span, offset) for span in added]
    return changed


def _compare_minutes_added(data, old, changed, new):
    rules, holidays = changed["rules"], _holidays(changed)
    rates = {employee["id"]: employee["rate"] for employee in changed["employees"]}
    added = {(start // WEEK, name): start for name, start, _ in _spans(changed)[len(data["shifts"]):]}
    if new.keys() != old.keys() | added.keys():
        return "added minutes are not in the week in which they are worked"
    for key, entry in new.items():
        if key not in added:
            if entry != old[key]:
                return "added minutes change another entry"
            continue
        paid, overtime, pay = old.get(key, (0, 0, 0))
        minute = added[key]
        more = entry[1] - overtime
        if entry[0] != paid + 1 or more not in (0, 1):
            return "an added minute does not add one paid minute"
        percents = [0]
        if minute // DAY in holidays:
            percents.append(rules["holiday_percent"])
            if more:
                return "an added minute on a holiday is overtime"
        else:
            if (overtime > 0 or rules["weekly_limit"] == 0) and not more:
                return "a minute added after the limit is not overtime"
            if paid < rules["weekly_limit"] and more:
                return "a minute added before the limit is overtime"
            if paid >= rules["weekly_limit"] and not more and not holidays & set(range(key[0] * 7, key[0] * 7 + 7)):
                return "a minute added at the limit is not overtime"
        if more:
            percents.append(rules["overtime_percent"])
        if not 360 <= minute % DAY < 1320:
            percents.append(rules["night_percent"])
        gain = rates[key[1]] * (100 + max(percents))
        if not _gained(entry[2] - pay, gain, gain, exact=key not in old):
            return "an added minute earns the wrong amount"
    return None


# "limit". Kind 3: another `weekly_limit`. Overtime: the first `weekly_limit` minutes are regular and all later ones are
# overtime, so where there is overtime, it grows or shrinks by as much as the limit moves. At a limit of 0 every minute
# that is not on a holiday is overtime.
# Extras: a minute that becomes overtime gains at most `overtime_percent`, and at least what that is above `night_percent`.

def _limit(data, rng):
    if not data["shifts"]:
        return None
    limit = data["rules"]["weekly_limit"]
    new = rng.choice([0, 0, limit - 1, limit - rng.randint(1, 300), limit + 1, limit + rng.randint(1, 300), limit // 2])
    new = min(max(new, 0), 10080)
    if new == limit:
        return None
    changed = copy.deepcopy(data)
    changed["rules"]["weekly_limit"] = new
    return changed


def _compare_limit(data, old, changed, new):
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    if old.keys() != new.keys():
        return "another limit gives other entries"
    holidays, rules = _holidays(data), data["rules"]
    limit = changed["rules"]["weekly_limit"]
    down = rules["weekly_limit"] - limit
    for key in old:
        # From here on, `high` is the entry at the higher limit.
        high, low = (old[key], new[key]) if down > 0 else (new[key], old[key])
        if high[0] != low[0]:
            return "another limit gives other paid minutes"
        moved = low[1] - high[1]
        if not 0 <= moved <= abs(down) or (high[1] > 0 and moved != abs(down)):
            return "overtime does not move with the limit"
        if limit == 0 and not holidays & set(range(key[0] * 7, key[0] * 7 + 7)) and new[key][1] != new[key][0]:
            return "a regular minute at a limit of 0"
        most = moved * rates[key[1]] * rules["overtime_percent"]
        least = moved * rates[key[1]] * max(0, rules["overtime_percent"] - rules["night_percent"])
        if not _gained(low[2] - high[2], least, most):
            return "pay does not move with the limit"
    return None


# "kept". Kind 3: shifts are taken away. Overtime and Rounding are worked out for each employee and each week, so an
# employee's week that keeps all its shifts keeps its entry.

def _kept(data, rng):
    spans = _spans(data)
    keys = sorted({(week, name) for name, start, end in spans for week in (start // WEEK, (end - 1) // WEEK)})
    if len(keys) < 2:
        return None
    rng.shuffle(keys)
    keep, seen = set(), set()
    for week, name in keys[:rng.randint(1, len(keys) - 1)]:
        if name not in seen:
            seen.add(name)
            keep.add((week, name))
    kept = [shift for shift, (name, start, end) in zip(data["shifts"], spans)
            if {(start // WEEK, name), ((end - 1) // WEEK, name)} & keep]
    if len(kept) == len(spans):
        return None
    changed = copy.deepcopy(data)
    changed["shifts"] = copy.deepcopy(kept)
    return changed


def _compare_kept(data, old, changed, new):
    before, after = _by_week(data), _by_week(changed)
    if not new.keys() <= after.keys():
        return "an entry without a shift"
    for key, spans in after.items():
        if spans == before[key] and old.get(key) != new.get(key):
            return "an entry changes with the shifts of another employee or week"
    return None


# "holiday work". Kind 3: shifts without a break are added between 06:00 and 22:00 on a holiday, at most one to a week of an
# employee. If the day was no holiday before, nobody worked on it.
# Overtime: minutes on a holiday use up none of `weekly_limit` and are never overtime. Extras: they earn `holiday_percent`.

def _holiday_work(data, rng):
    spans, offset, holidays = _spans(data), _offset(data), _holidays(data)
    room = 100 - len(spans)
    keys = sorted({(start // WEEK, name) for name, start, _ in spans})
    if not keys or not room:
        return None
    worked, busy = set(), set()
    for name, start, end in spans:
        for day in range(start // DAY, (end - 1) // DAY + 1):
            worked.add(day)
            busy.add((name, day))
    rng.shuffle(keys)
    changed, added = copy.deepcopy(data), []
    for week, name in keys:
        days = [day for day in range(week * 7, week * 7 + 7) if (name, day) not in busy and _allowed_day(day)
                and (day in holidays or (day not in worked and len(holidays) < 50))]
        if not days or len(added) == min(room, 3):
            continue
        day = rng.choice(days)
        length = rng.randint(1, min(960, data["rules"]["break_after"]))
        if rng.random() < 0.6:
            length = min(960, data["rules"]["break_after"])
        start = day * DAY + rng.choice([360, 1320 - length, rng.randint(360, 1320 - length)])
        span = (name, start, start + length)
        if not _allowed([span], offset):
            continue
        added.append(span)
        if day not in holidays:
            holidays.add(day)
            changed["site"]["holidays"].append(_date(day))
    if not added:
        return None
    changed["shifts"] += [_shift(*span, offset) for span in added]
    return changed


def _compare_holiday_work(data, old, changed, new):
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    added = {(start // WEEK, name): end - start for name, start, end in _spans(changed)[len(data["shifts"]):]}
    if new.keys() != old.keys() | added.keys():
        return "work added on a holiday gives other entries"
    for key, entry in new.items():
        paid, overtime, pay = old.get(key, (0, 0, 0))
        length = added.get(key, 0)
        if entry[:2] != (paid + length, overtime):
            return "work added on a holiday gives the wrong minutes"
        gain = length * rates[key[1]] * (100 + data["rules"]["holiday_percent"])
        if not (_gained(entry[2] - pay, gain, gain, exact=key not in old) if length else entry[2] == pay):
            return "work added on a holiday earns the wrong amount"
    return None


# "all holidays". Kind 3: every day with work becomes a holiday. Overtime: then no minute is overtime. Breaks: paid minutes
# stay. Extras: every minute earns `holiday_percent`, or `night_percent` if that applies and is higher.

def _all_holidays(data, rng):
    holidays = _holidays(data)
    days = {day for _, start, end in _spans(data) for day in range(start // DAY, (end - 1) // DAY + 1)} - holidays
    if not days or len(days) + len(holidays) > 50 or not all(_allowed_day(day) for day in days):
        return None
    changed = copy.deepcopy(data)
    changed["site"]["holidays"] += [_date(day) for day in sorted(days)]
    rng.shuffle(changed["site"]["holidays"])
    return changed


def _compare_all_holidays(data, old, changed, new):
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    holiday, night = data["rules"]["holiday_percent"], data["rules"]["night_percent"]
    if old.keys() != new.keys():
        return "more holidays give other entries"
    for key, (paid, overtime, pay) in new.items():
        if paid != old[key][0] or overtime != 0:
            return "wrong minutes when every day is a holiday"
        least = paid * rates[key[1]] * (100 + holiday)
        most = paid * rates[key[1]] * (100 + max(holiday, night))
        if not _gained(pay, least, most, exact=True):
            return "wrong pay when every day is a holiday"
    return None


COMPARE = {"rewritten": _compare_rewritten, "rates": _compare_rates, "minutes added": _compare_minutes_added,
           "limit": _compare_limit, "kept": _compare_kept, "holiday work": _compare_holiday_work,
           "all holidays": _compare_all_holidays}


def _gained(cents, least, most, exact=False):
    """Whether pay can differ by `cents` if the exact amount differs by `least` to `most`, in 6000ths of a cent.

    Rounding: `exact` says that only one of the two amounts was rounded, half a cent up. Otherwise both were."""
    if exact:
        return least - 3000 < 6000 * cents <= most + 3000
    return least - 6000 < 6000 * cents < most + 6000


def _entries(output):
    """{(number of the week, employee): (paid, overtime, pay)}"""
    return {((date.fromisoformat(entry["week"]) - SUNDAY.date()).days // 7, entry["employee"]):
            (entry["paid_minutes"], entry["overtime_minutes"], entry["pay"]) for entry in output}


def _offset(data):
    text = data["site"]["utc_offset"]
    return (int(text[1:3]) * 60 + int(text[4:])) * (-1 if text[0] == "-" else 1)


def _write_offset(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _spans(data):
    """(employee, start, end) of each shift as it was clocked, in site time."""
    offset = _offset(data)
    return [(shift["employee"], *((datetime.strptime(shift[name], "%Y-%m-%dT%H:%MZ") - SUNDAY) // timedelta(minutes=1)
                                  + offset for name in ("start", "end"))) for shift in data["shifts"]]


def _shift(name, start, end, offset):
    write = [(SUNDAY + timedelta(minutes=at - offset)).strftime("%Y-%m-%dT%H:%MZ") for at in (start, end)]
    return {"employee": name, "start": write[0], "end": write[1]}


def _allowed(spans, offset):
    return all(FIRST <= start - offset and end - offset <= LAST for _, start, end in spans)


def _allowed_day(day):
    return FIRST <= day * DAY <= LAST


def _date(day):
    return (SUNDAY + timedelta(days=day)).date().isoformat()


def _holidays(data):
    return {(date.fromisoformat(day) - SUNDAY.date()).days for day in data["site"]["holidays"]}


def _by_week(data):
    """{(week, employee): the clocked shifts that touch it}"""
    found = {}
    for name, start, end in _spans(data):
        for week in range(start // WEEK, (end - 1) // WEEK + 1):
            found.setdefault((week, name), set()).add((start, end))
    return found


def _clocked(data):
    """{(week, employee): minutes clocked in that week}"""
    return {(week, name): sum(min(end, (week + 1) * WEEK) - max(start, week * WEEK) for start, end in spans)
            for (week, name), spans in _by_week(data).items()}
