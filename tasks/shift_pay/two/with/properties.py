"""Properties of shift_pay. The number in each comment is the kind: 1 a fact, 2 a total, 3 the effect of a change."""
import copy
from datetime import date, datetime, timedelta

DAY, WEEK = 1440, 10080
ZERO = datetime(2000, 1, 2)  # a Sunday; site minutes are counted from here
FIRST = (datetime(2000, 1, 1) - ZERO) // timedelta(minutes=1)
LAST = (datetime(2100, 1, 1) - ZERO) // timedelta(minutes=1) - 1
KEYS = {"week", "employee", "paid_minutes", "overtime_minutes", "pay"}
PERCENTS = ("night_percent", "overtime_percent", "holiday_percent")


# ---- the output alone, or against the input

def check(data, output):
    rules = data["rules"]
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    spans = _spans(data)

    # 1, Output: a list of objects with these keys, text for names, whole numbers for the rest.
    if type(output) is not list:
        return "not a list"
    for entry in output:
        if type(entry) is not dict or set(entry) != KEYS:
            return "an entry is not an object with the five keys"
        if type(entry["week"]) is not str or type(entry["employee"]) is not str:
            return "week or employee is not a string"
        for name in ("paid_minutes", "overtime_minutes", "pay"):
            if type(entry[name]) not in (int, float) or entry[name] != entry[name] // 1:
                return f"{name} is not a whole number"

    # 1, Output: ordered by week, then by employee, with one entry for each pair.
    order = [(entry["week"], entry["employee"]) for entry in output]
    if any(first >= second for first, second in zip(order, order[1:])):
        return "the entries are out of order or repeated"

    # 1, Output: the employees named are those that have a shift; every shift has a paid minute.
    if {entry["employee"] for entry in output} != set(spans):
        return "the employees in the output are not those with shifts"

    totals = dict.fromkeys(spans, 0)
    for entry in output:
        paid, overtime, employee = entry["paid_minutes"], entry["overtime_minutes"], entry["employee"]
        totals[employee] += paid

        # 1, Site time: a week is named by a Sunday.
        try:
            day = date.fromisoformat(entry["week"])
        except ValueError:
            return "week is not a date"
        if day.isoformat() != entry["week"] or day.isoweekday() != 7:
            return "week is not a Sunday written YYYY-MM-DD"

        # 1, Site time: some shift of the employee reaches into the week named.
        begins = _day(entry["week"]) * DAY
        if not any(start < begins + WEEK and end > begins for start, end in spans[employee]):
            return "an entry for a week in which the employee has no shift"

        # 1, Output: at least one paid minute; overtime is a part of the paid minutes.
        if paid < 1 or not 0 <= overtime <= paid:
            return "paid_minutes or overtime_minutes is out of bounds"

        # 1, Overtime: no overtime before the first weekly_limit minutes of the week are used up.
        if overtime > max(0, paid - rules["weekly_limit"]):
            return "more overtime than there are paid minutes over the limit"

        # 1, Extras and Rounding: some whole number of minutes, each at a whole percentage, comes to this pay.
        low, high = _percent_minutes(entry["pay"], rates[employee])
        if low > high:
            return "no sum of whole percentages comes to this pay"

        # 1, Extras: every paid minute earns the rate, and an overtime minute overtime_percent or more on top.
        if high < 100 * paid + rules["overtime_percent"] * overtime:
            return "pay is below the rate for the paid minutes and the overtime"

        # 1, Extras: no minute earns more than the highest of the three percentages on top.
        most = max(rules[name] for name in PERCENTS)
        if most and low > (100 + most) * paid:
            return "pay is above the rate with the highest percentage"

    # 2, Breaks: over all weeks, the clocked minutes are paid, except at most one break for each shift.
    for employee, total in totals.items():
        clocked = sum(end - start for start, end in spans[employee])
        if not clocked - rules["break_minutes"] * len(spans[employee]) <= total <= clocked:
            return "the paid minutes of all weeks don't fit the clocked minutes"
    return None


# ---- changed inputs

def changes(data, rng):
    if not data["shifts"]:
        return []
    made = [("same paid minutes, other shifts", _recut(data, rng)), ("same site time, other clock", _reclock(data, rng)),
            ("short shifts added", _add_shifts(data, rng)), ("other limit and percentages", _other_rules(data, rng))]
    return [(name, changed) for name, changed in made if changed]


def compare(name, data, output, changed, changed_output):
    before, after = _entries(output), _entries(changed_output)
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    new_rates = {employee["id"]: employee["rate"] for employee in changed["employees"]}

    if name == "same paid minutes, other shifts":
        # 3, Breaks: a shift is cut into shifts that cover the same paid minutes, none long enough for a break. No effect.
        # The order of the shifts has no effect either, nor has the length of a break that no shift has.
        return None if before == after else "the same paid minutes, clocked as other shifts, give another answer"

    if name == "same site time, other clock":
        # 3, Site time: UTC times and the offset move against each other, so site time stays. No effect.
        # 3, Site time: shifts and holidays move by whole weeks. The week names move along, nothing else changes.
        # 3, Extras: a holiday on which nobody works and an employee without shifts have no effect.
        moved = min(min(chain) for chain in _spans(changed).values())[0] - min(min(chain) for chain in _spans(data).values())[0]
        shifted = {(week + moved // DAY, employee): entry for (week, employee), entry in before.items()}
        if shifted.keys() != after.keys():
            return "moved by whole weeks, or on another clock, the weeks don't move along"
        for key, (paid, overtime, pay) in shifted.items():
            if after[key][:2] != (paid, overtime):
                return "the minutes change with the clock, the week or the rate"
            # 3, Extras and Rounding: pay is proportional to the rate, up to the one rounding.
            low, high = _percent_minutes(pay, rates[key[1]])
            new_low, new_high = _percent_minutes(after[key][2], new_rates[key[1]])
            if low > new_high or new_low > high:
                return "pay does not follow the rate"
        return None

    if name == "short shifts added":
        return _compare_added(data, before, changed, after, rates)

    if name == "other limit and percentages":
        rules, new = data["rules"], changed["rules"]
        # 3, Overtime: neither the limit nor a percentage has an effect on which minutes are paid.
        if {key: entry[0] for key, entry in before.items()} != {key: entry[0] for key, entry in after.items()}:
            return "paid minutes change with the limit or the percentages"
        holidays = {_day(day) // 7 * 7 for day in data["site"]["holidays"]}
        raised = new["weekly_limit"] - rules["weekly_limit"]
        for key, (paid, overtime, pay) in before.items():
            _, new_overtime, new_pay = after[key]
            # 3, Overtime: a limit higher by n makes the first n overtime minutes regular. Percentages have no effect on it.
            most, least = (overtime, new_overtime) if raised >= 0 else (new_overtime, overtime)
            if least != max(0, most - abs(raised)):
                return "overtime does not follow the limit"
            # 3, Overtime: a limit lowered to 0 leaves no regular time in a week without a holiday.
            if raised < 0 and new["weekly_limit"] == 0 and key[0] not in holidays and new_overtime != paid:
                return "regular time is left with a limit of 0"
            # 3, Extras: a higher limit and lower percentages never raise pay; a lower limit and higher ones never lower it.
            if raised >= 0 and all(new[p] <= rules[p] for p in PERCENTS) and new_pay > pay:
                return "pay rises with a higher limit and lower percentages"
            if raised <= 0 and all(new[p] >= rules[p] for p in PERCENTS) and new_pay < pay:
                return "pay falls with a lower limit and higher percentages"
    return None


def _compare_added(data, before, changed, after, rates):
    rules = data["rules"]
    holidays = {_day(day) for day in data["site"]["holidays"]}
    old, added = _spans(data), {}
    for employee, chain in _spans(changed).items():
        for span in set(chain) - set(old.get(employee, [])):
            added[span[0] // WEEK * 7, employee] = span

    # 3, Output: a shift inside one week of one employee has no effect on other weeks and employees.
    if after.keys() != before.keys() | added.keys():
        return "an added shift doesn't add its own week, or adds another"
    for key in after:
        if key not in added and after[key] != before[key]:
            return "an added shift changes another week or employee"

    for key, (start, end) in added.items():
        paid, overtime, pay = before.get(key, (0, 0, 0))
        new_paid, new_overtime, new_pay = after[key]
        length = end - start
        # 3, Breaks: a shift of 60 minutes or less has no break, so all its minutes are paid.
        if new_paid != paid + length:
            return "the minutes of an added short shift are not all paid in its week"

        rate = rates[key[1]]
        low, high = _percent_minutes(pay, rate) if key in before else (0, 0)
        new_low, new_high = _percent_minutes(new_pay, rate)
        night = rules["night_percent"] if start % DAY >= 1320 or start % DAY < 360 else 0
        others = [other for other in old.get(key[1], []) if other[0] < (key[0] + 7) * DAY]
        last = all(other[1] <= start for other in others)
        if start // DAY in holidays:
            # 3, Overtime: paid minutes on a holiday use up none of the limit and are never overtime.
            if new_overtime != overtime:
                return "a shift added on a holiday changes the overtime"
            # 3, Extras: added minutes on a holiday earn the higher of the holiday and night percentages, others stay.
            least = most = max(rules["holiday_percent"], night)
        else:
            # 3, Overtime: once the limit is used up, every added minute makes one more minute of overtime.
            if overtime > 0 or rules["weekly_limit"] == 0:
                if new_overtime != overtime + length:
                    return "a shift added to a week with overtime doesn't add its length to it"
            elif new_overtime > length:
                return "a shift added brings more overtime than its length"
            if new_overtime == 0:
                # 3, Extras: added minutes in a week without overtime earn night_percent at night, else no extra.
                least = most = night
            elif overtime > 0 and last:
                # 3, Overtime and Extras: minutes added after all others are overtime and earn the higher percentage.
                least = most = max(rules["overtime_percent"], night)
            else:
                # 3, Extras: each added minute earns its own extra and makes at most one minute overtime.
                least, most = night, night + rules["overtime_percent"]
        if new_high < low + length * (100 + least) or new_low > high + length * (100 + most):
            return "the pay for an added short shift is not what its minutes earn"
    return None


def _recut(data, rng):
    """The same paid minutes in other shifts, or None if that takes more than 100."""
    changed = copy.deepcopy(data)
    rules, offset = changed["rules"], _offset(data)
    limit = rules["break_after"]
    exact, pieces = False, []
    for employee, chain in _spans(data).items():
        for start, end in chain:
            exact = exact or end - start == limit
            if end - start > limit:
                end -= rules["break_minutes"]
            while end - start > limit:
                pieces.append((employee, start, start + limit))
                start += limit
            pieces.append((employee, start, end))
    if len(pieces) > 100:
        return None
    room = 100 - len(pieces)
    shifts = []
    for employee, start, end in pieces:
        cuts = [cut for day in range(start // DAY, end // DAY + 1) for cut in (day * DAY, day * DAY + 360, day * DAY + 1320)
                if start < cut < end]
        cuts = [cut for cut in cuts if cut % DAY == 0 or rng.random() < 0.4]
        if end - start > 1 and rng.random() < 0.4:
            cuts.append(rng.randint(start + 1, end - 1))
        cuts = sorted(set(cuts))[:room]
        room -= len(cuts)
        shifts += [(employee, *span) for span in zip([start, *cuts], [*cuts, end])]
    rng.shuffle(shifts)
    changed["shifts"] = [_shift(*shift, offset) for shift in shifts]
    longest = max(60, max(end - start for _, start, end in shifts))
    rules["break_after"] = min(1440, longest + rng.randint(1, 200)) if exact else longest
    rules["break_minutes"] = rng.choice([n for n in range(1, 61) if n != rules["break_minutes"]])
    return changed


def _reclock(data, rng):
    """The same site time on another UTC offset, some weeks earlier or later, at other rates."""
    changed = copy.deepcopy(data)
    spans, offset = _spans(data), _offset(data)
    holidays = [_day(day) for day in data["site"]["holidays"]]
    touched = {day for chain in spans.values() for start, end in chain for day in range(start // DAY, (end - 1) // DAY + 1)}
    beside = sorted({day + step for day in touched for step in (-1, 1)} - touched - set(holidays))
    extra = rng.sample(beside, min(len(beside), 50 - len(holidays), rng.randint(0, 2)))

    times = [minute for chain in spans.values() for span in chain for minute in span]
    for _ in range(20):
        new = rng.choice([rng.randint(-720, 840), 15 * rng.randint(-48, 56)])
        if new == offset:
            continue
        days = [day * DAY for day in holidays + extra]
        fewest = -((min([min(times) - new, *days]) - FIRST) // WEEK)
        most = (LAST - max([max(times) - new, *[day + DAY - 1 for day in days]])) // WEEK
        if fewest <= most:
            break
        extra = []
    else:
        return None
    moved = rng.randint(fewest, most) * WEEK
    changed["site"]["utc_offset"] = f"{'-' if new < 0 else '+'}{abs(new) // 60:02}:{abs(new) % 60:02}"
    changed["site"]["holidays"] = [(ZERO + timedelta(minutes=day * DAY + moved)).date().isoformat() for day in holidays + extra]
    changed["shifts"] = [_shift(employee, start + moved, end + moved, new)
                         for employee, chain in spans.items() for start, end in chain]
    for employee in changed["employees"]:
        rates = [6000, 12000, 18000] if employee["rate"] % 6000 else [3000, 9000, 15000]
        employee["rate"] = rng.choice([*rates, rng.randint(1, 20000)])
    ids = {employee["id"] for employee in changed["employees"]}
    idle = [name for name in ("0", "a0", "idle", "zzz") if name not in ids]
    if len(ids) < 20 and idle and rng.random() < 0.5:
        changed["employees"].append({"id": rng.choice(idle), "rate": rng.randint(1, 20000)})
    for part in (changed["employees"], changed["shifts"], changed["site"]["holidays"]):
        rng.shuffle(part)
    return changed


def _add_shifts(data, rng):
    """At most one short shift more in a week of an employee, inside one day and either all at night or all by day."""
    spans, offset = _spans(data), _offset(data)
    holidays = [_day(day) for day in data["site"]["holidays"]]
    weeks = sorted({minute // WEEK for chain in spans.values() for start, end in chain for minute in (start, end - 1)})
    near = [day for day in holidays if weeks[0] <= day // 7 <= weeks[-1] and day // 7 in weeks]
    people = [employee["id"] for employee in data["employees"]]
    if len(people) > 1:
        people = rng.sample(people, rng.randint(max(1, len(people) // 2), len(people)))
    shifts = []
    for employee in people:
        chain = spans.get(employee, [])
        used = set()
        for want in ("holiday", "last", rng.choice(["holiday", "last", "any"])):
            for _ in range(8):
                length = rng.choice([60, rng.randint(1, 60)])
                if want == "last" and chain:
                    week = rng.choice(weeks)
                    ends = [end for start, end in chain if start < (week + 1) * WEEK and end > week * WEEK]
                    start = max(ends, default=week * WEEK)
                    if rng.random() < 0.7:
                        clock = rng.choice([0, 360, 1320, 1440 - length, 360 - length, 1320 - length])
                        start += (clock - start) % DAY
                else:
                    day = rng.choice(near) if want == "holiday" and near else rng.choice(weeks) * 7 + rng.randint(0, 6)
                    if want == "any":
                        day = rng.choice(weeks) * 7 + rng.choice([-1, 0, 6, 7])
                    start = day * DAY + rng.choice([0, 1440 - length, 360, 360 - length, 1320, 1320 - length])
                end = start + length
                if (start // WEEK in used or _part(start) != _part(end - 1)
                        or any(start < other[1] and other[0] < end for other in chain)
                        or start - offset < FIRST or end - offset > LAST):
                    continue
                used.add(start // WEEK)
                shifts.append(_shift(employee, start, end, offset))
                break
    rng.shuffle(shifts)
    shifts = shifts[:100 - len(data["shifts"])]
    if not shifts:
        return None
    changed = copy.deepcopy(data)
    for shift in shifts:
        changed["shifts"].insert(rng.randint(0, len(changed["shifts"])), shift)
    return changed


def _other_rules(data, rng):
    """A higher limit with lower percentages, or a lower limit with higher ones."""
    changed = copy.deepcopy(data)
    rules = changed["rules"]
    limit = rules["weekly_limit"]
    if rng.random() < 0.5:
        rules["weekly_limit"] = rng.choice([limit, min(WEEK, limit + rng.randint(1, 120))])
        zero = rng.random() < 0.6
        for name in PERCENTS:
            rules[name] = 0 if zero or name == "overtime_percent" else rng.randint(0, rules[name])
    else:
        rules["weekly_limit"] = rng.choice([0, 0, rng.randint(0, limit)])
        same = rng.randint(max(rules[name] for name in PERCENTS), 200) if rng.random() < 0.6 else None
        for name in PERCENTS:
            rules[name] = same if same is not None else rng.randint(rules[name], 200)
    return None if changed == data else changed


# ---- helpers

def _percent_minutes(pay, rate):
    """The lowest and highest sum of percentages (100 for each minute, and the extras) that rounds to this pay at this rate."""
    pay = int(pay)
    return -((1 - 2 * pay) * 3000 // rate), -(-(2 * pay + 1) * 3000 // rate) - 1


def _entries(output):
    return {(_day(entry["week"]), entry["employee"]): (entry["paid_minutes"], entry["overtime_minutes"], entry["pay"])
            for entry in output}


def _offset(data):
    text = data["site"]["utc_offset"]
    return (int(text[1:3]) * 60 + int(text[4:])) * (-1 if text[0] == "-" else 1)


def _spans(data):
    """{employee: [(start, end), ...]} in site minutes, for those with shifts."""
    offset, spans = _offset(data), {}
    for shift in data["shifts"]:
        start, end = ((datetime.fromisoformat(shift[name][:-1]) - ZERO) // timedelta(minutes=1) for name in ("start", "end"))
        spans.setdefault(shift["employee"], []).append((start + offset, end + offset))
    return spans


def _shift(employee, start, end, offset):
    start, end = ((ZERO + timedelta(minutes=minute - offset)).strftime("%Y-%m-%dT%H:%MZ") for minute in (start, end))
    return {"employee": employee, "start": start, "end": end}


def _day(text):
    return (date.fromisoformat(text) - ZERO.date()).days


def _part(minute):
    """The day, and which part of it: before 06:00, by day, or from 22:00."""
    return minute // DAY, (minute % DAY >= 360) + (minute % DAY >= 1320)
