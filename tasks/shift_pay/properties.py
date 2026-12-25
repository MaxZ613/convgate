"""What must hold for any right answer of shift_pay, without working out any pay from the shifts.

Kinds: 1 a fact about the output, 2 a conserved total, 3 how the output follows a change of the input.
"""
import copy
from datetime import date, datetime, timedelta
from fractions import Fraction
from math import floor

KEYS = {"week", "employee", "paid_minutes", "overtime_minutes", "pay"}
FORM, MINUTE = "%Y-%m-%dT%H:%MZ", timedelta(minutes=1)


def moment(text):
    return datetime(int(text[:4]), int(text[5:7]), int(text[8:10]), int(text[11:13]), int(text[14:16]))


def offset_of(data):
    text = data["site"]["utc_offset"]
    return (int(text[1:3]) * 60 + int(text[4:])) * (-1 if text[0] == "-" else 1)


def lasts(shift):
    return (moment(shift["end"]) - moment(shift["start"])) // MINUTE


def rounded(cents):
    """Rounding: halfway goes up."""
    return floor(cents + Fraction(1, 2))


def earned(rate, minutes, percent):
    """Extras: what minutes of one kind earn, exactly."""
    return Fraction(minutes * rate * (100 + percent), 6000)


def is_whole(value):
    return type(value) is int or type(value) is float and value.is_integer()


def check(data, output):
    rules, rates = data["rules"], {employee["id"]: employee["rate"] for employee in data["employees"]}
    if type(output) is not list:
        return "not a list"
    offset, touched = timedelta(minutes=offset_of(data)), {name: set() for name in rates}
    for shift in data["shifts"]:
        for end in (moment(shift["start"]) + offset, moment(shift["end"]) + offset - MINUTE):
            touched[shift["employee"]].add(end.date() - timedelta(end.isoweekday() % 7))
    most = max(rules["night_percent"], rules["overtime_percent"], rules["holiday_percent"])
    order = []
    for row in output:
        # kind 1 (Output): shape
        if type(row) is not dict or set(row) != KEYS or not all(is_whole(row[k]) for k in ("paid_minutes", "overtime_minutes", "pay")):
            return "an entry has the wrong shape"
        # kind 1 (Site time, Output): a week is named by its Sunday, and someone of the input worked in it
        if row["employee"] not in rates or date.fromisoformat(row["week"]) not in touched[row["employee"]]:
            return "an entry is for a week in which the employee has no shift"
        paid = row["paid_minutes"]
        # kind 1 (Output): only weeks with paid minutes
        if paid < 1:
            return "an entry has no paid minutes"
        # kind 1 (Overtime): a bound; the first weekly_limit minutes of a week are never overtime
        if not 0 <= row["overtime_minutes"] <= max(0, paid - rules["weekly_limit"]):
            return "more overtime than minutes beyond the limit"
        # kind 1 (Extras): bounds; a minute earns no less than the rate and at most one extra, the highest there is
        rate = rates[row["employee"]]
        if not rounded(earned(rate, paid, 0)) <= row["pay"] <= rounded(earned(rate, paid, most)):
            return "the pay is below the rate or above the rate with the highest extra"
        order.append((row["week"], row["employee"]))
    # kind 1 (Output): the order, with one entry per week and employee
    if any(a >= b for a, b in zip(order, order[1:])):
        return "the entries are not in order"
    # kind 1 (Output): whoever has a shift has an entry, because no break is as long as its shift
    if {name for _, name in order} != {shift["employee"] for shift in data["shifts"]}:
        return "an employee with shifts has no entry"
    # kind 2 (Breaks): over everybody and all weeks, all minutes are paid but the breaks of the longer shifts
    lengths = [lasts(shift) for shift in data["shifts"]]
    unpaid = rules["break_minutes"] * sum(length > rules["break_after"] for length in lengths)
    if sum(row["paid_minutes"] for row in output) != sum(lengths) - unpaid:
        return "the paid minutes don't add up to the minutes of all shifts without their breaks"
    return None


# ---- changes ----

def later(text, minutes):
    return (moment(text) + minutes * MINUTE).strftime(FORM)


def same(data, rng):
    """Many edits at once, none of which has an effect."""
    new = copy.deepcopy(data)
    rules, shifts = new["rules"], []
    # Breaks: `break_after` only says which shifts are longer than it
    lengths = [lasts(shift) for shift in data["shifts"]]
    short = max([n for n in lengths if n <= rules["break_after"]] + [60])
    long = min([n for n in lengths if n > rules["break_after"]] + [1441])
    rules["break_after"] = rng.choice([short, long - 1, rng.randint(short, long - 1)])
    room = 100 - len(data["shifts"])
    for shift in new["shifts"]:
        length = lasts(shift)
        # Breaks: the break is the last minutes of the shift, so a shift that ends before it earns the same
        if rules["break_after"] < length <= rules["break_after"] + rules["break_minutes"]:
            length -= rules["break_minutes"]
            shift["end"] = later(shift["start"], length)
        # Input: two shifts may touch; without breaks, one shift cut in two is the same work
        if 1 < length <= rules["break_after"] and room and rng.random() < 0.5:
            middle, room = later(shift["start"], rng.randint(1, length - 1)), room - 1
            shifts.append(shift | {"end": middle})
            shift["start"] = middle
        shifts.append(shift)
    new["shifts"] = shifts
    # Site time: it is UTC plus the offset, so another offset with other UTC times gives the same site time
    offset, other = offset_of(data), rng.choice([rng.randint(-720, 840), -720, 840, 0])
    new["site"]["utc_offset"] = f"{'-' if other < 0 else '+'}{abs(other) // 60:02}:{abs(other) % 60:02}"
    for shift in shifts:
        shift["start"], shift["end"] = later(shift["start"], offset - other), later(shift["end"], offset - other)
    # Output: an employee without shifts has no entry
    if len(new["employees"]) < 20 and all(employee["id"] != "0new" for employee in data["employees"]):
        new["employees"].append({"id": "0new", "rate": 100})
    for rows in (shifts, new["employees"], new["site"]["holidays"]):
        rng.shuffle(rows)
    return new


def percents(data, rng):
    """All percentages go up, or all go down, each by its own amount."""
    new = copy.deepcopy(data)
    up = rng.random() < 0.5
    for name in ("night_percent", "overtime_percent", "holiday_percent"):
        now = data["rules"][name]
        new["rules"][name] = rng.choice([now, rng.randint(now, 200), 200] if up else [now, rng.randint(0, now), 0])
    return new


def festive(data, rng):
    """Every day with work becomes a holiday, and no other percentage is above that of holidays."""
    new = copy.deepcopy(data)
    offset, days = timedelta(minutes=offset_of(data)), set(data["site"]["holidays"])
    for shift in data["shifts"]:
        for key in ("start", "end"):
            days.add(str((moment(shift[key]) + offset).date()))
    if len(days) > 50:
        return None
    new["site"]["holidays"] = rng.sample(sorted(days), len(days))
    rules = new["rules"]
    most = max(rules["night_percent"], rules["overtime_percent"])
    rules["holiday_percent"] = rng.randint(most, 200)
    return new


def limit(data, rng):
    new = copy.deepcopy(data)
    now = data["rules"]["weekly_limit"]
    new["rules"]["weekly_limit"] = rng.choice([0, min(10080, now + rng.randint(1, 600)), max(0, now - rng.randint(1, 600))])
    return new


def rates(data, rng):
    new = copy.deepcopy(data)
    most = 20000 // max([employee["rate"] for employee in data["employees"]] or [20000])
    for employee in new["employees"]:
        employee["rate"] *= min(most, 60)
    return new


# New employees. Each has one kind of work that a single rule decides: (name, [(from, to) in minutes of its day, ...],
# [(minutes, whether at night), ...])
WORK = [
    ("newaday", [(1260, 1320)], [(60, False)]),
    ("newbnight", [(1320, 1380)], [(60, True)]),
    ("newcnight", [(300, 360)], [(60, True)]),
    ("newdday", [(360, 420)], [(60, False)]),
    ("neweminute", [(720, 721)], [(1, False)]),
    ("newfpair", [(600, 601), (601, 602)], [(2, False)]),
    ("newgpast", [(1319, 1321)], [(1, False), (1, True)]),
    ("newhearly", [(359, 361)], [(1, True), (1, False)]),
    ("newimidnight", [(0, 30)], [(30, True)]),
]


def newcomers(data, rng):
    new = copy.deepcopy(data)
    after, limit = data["rules"]["break_after"], data["rules"]["weekly_limit"]
    if 0 < limit < 60 or len(data["shifts"]) > 88 or len(data["employees"]) > 12 or not data["shifts"]:
        return None
    if any("new" in employee["id"] for employee in data["employees"]):
        return None
    offset, holidays = offset_of(data), data["site"]["holidays"]
    base = moment(rng.choice(data["shifts"])["start"]).replace(hour=0, minute=0)
    base -= timedelta(base.isoweekday() % 7)

    def hire(name, day, spans):
        new["employees"].append({"id": name, "rate": rng.choice([20, 30, 90, 150, 1530, 2000, 45])})
        for start, end in spans:
            new["shifts"].append({"employee": name, "start": later(day.strftime(FORM), start - offset),
                                  "end": later(day.strftime(FORM), end - offset)})

    for name, spans, _ in rng.sample(WORK, 4):
        hire(name, base + timedelta(rng.choice([0, 6, rng.randint(0, 13)])), spans)
    # one on both sides of the start of a week; one with a shift as long as `break_after`, or a minute longer
    if after >= 120:
        hire("newsunday", base + timedelta(6), [(1380, 1500)])
    hire("newbreak", base + timedelta(rng.randint(0, 6)), [(0, min(1440, after + rng.randint(0, 1)))])
    # one who works ten minutes beyond the limit by day, none of them on a holiday
    days = [day for day in (base + timedelta(n) for n in range(7)) if str(day.date()) not in holidays]
    if limit + 10 <= min(after, 960) and days:
        hire("newovertime", rng.choice(days), [(360, 370 + limit)])
    rng.shuffle(new["shifts"])
    return new


def changes(data, rng):
    made = [same, newcomers, rng.choice([festive, percents, limit]), rng.choice([festive, percents, limit, rates])]
    made = [(change.__name__, change(data, rng)) for change in dict.fromkeys(made)]
    rng.shuffle(made)
    return [(name, new) for name, new in made if new and new != data]


def compare(name, data, output, changed, changed_output):
    return globals()["compare_" + name](data, output, changed, changed_output)


def compare_same(data, output, changed, changed_output):
    # kind 3: no edit made may have an effect; the rules are named in same()
    return None if output == changed_output else "a change without effect changed the answer"


def without(output, *names):
    return [{key: value for key, value in row.items() if key not in names} for row in output]


def compare_percents(data, output, changed, changed_output):
    # kind 3 (Output): the minutes count whether or not they earned a percentage
    if without(output, "pay") != without(changed_output, "pay"):
        return "other percentages changed the minutes"
    # kind 3 (Extras): higher percentages never earn less
    up = all(changed["rules"][name] >= value for name, value in data["rules"].items())
    low, high = (output, changed_output) if up else (changed_output, output)
    if any(a["pay"] > b["pay"] for a, b in zip(low, high)):
        return "higher percentages earned less"
    return None


def compare_festive(data, output, changed, changed_output):
    # kind 3 (Overtime): the paid minutes stay, and on holidays none of them is overtime
    if without(output, "pay", "overtime_minutes") != without(changed_output, "pay", "overtime_minutes"):
        return "holidays changed the paid minutes"
    if any(row["overtime_minutes"] for row in changed_output):
        return "there is overtime though every day is a holiday"
    # kind 3 (Extras): all the minutes paid before earn the percentage of holidays now, the highest, and no other
    rate = {employee["id"]: employee["rate"] for employee in data["employees"]}
    for row, new in zip(output, changed_output):
        if new["pay"] != rounded(earned(rate[row["employee"]], int(row["paid_minutes"]), changed["rules"]["holiday_percent"])):
            return "work on holidays doesn't earn just the highest percentage"
    return None


def compare_limit(data, output, changed, changed_output):
    if without(output, "pay", "overtime_minutes") != without(changed_output, "pay", "overtime_minutes"):
        return "another limit changed the paid minutes"
    more = changed["rules"]["weekly_limit"] - data["rules"]["weekly_limit"]
    low, high, more = (output, changed_output, more) if more > 0 else (changed_output, output, -more)
    # kind 3 (Overtime): a limit higher by so many minutes takes as many off the overtime of each week
    if any(b["overtime_minutes"] != max(0, a["overtime_minutes"] - more) for a, b in zip(low, high)):
        return "another limit didn't change the overtime by as much"
    return None


def compare_rates(data, output, changed, changed_output):
    if without(output, "pay") != without(changed_output, "pay"):
        return "other rates changed the minutes"
    times = changed["employees"][0]["rate"] // data["employees"][0]["rate"]
    # kind 3 (Rounding): the pay is rounded once, so it grows with the rate but for half a cent on each side
    if any(abs(b["pay"] - times * a["pay"]) * 2 > times + 1 for a, b in zip(output, changed_output)):
        return "the pay didn't grow with the rate"
    return None


def compare_newcomers(data, output, changed, changed_output):
    # kind 3 (Overtime): everything is worked out for each employee, so new ones change nothing for the others
    if [row for row in changed_output if not row["employee"].startswith("new")] != output:
        return "new employees changed the entries of the others"
    rules, offset = changed["rules"], timedelta(minutes=offset_of(changed))
    rate = {employee["id"]: employee["rate"] for employee in changed["employees"]}
    rows, begin = {}, {}
    for row in changed_output:
        rows.setdefault(row["employee"], []).append(row)
    for shift in changed["shifts"]:
        start = moment(shift["start"]) + offset
        begin[shift["employee"]] = min(start, begin.get(shift["employee"], start))
    work = {name: minutes for name, _, minutes in WORK}
    for name in (name for name in rate if name.startswith("new")):
        found, day = rows.get(name, []), begin[name].date()
        week = str(day - timedelta(day.isoweekday() % 7))
        if name == "newsunday":
            # kind 3 (Site time): a shift from Saturday to Sunday belongs to both weeks, here an hour each
            after = str(day + timedelta(1))
            if [(row["week"], row["paid_minutes"]) for row in found] != [(week, 60), (after, 60)]:
                return "a shift over the start of a week is not in both weeks"
            continue
        if name == "newbreak":
            # kind 3 (Breaks): a shift has its break only if it is longer than `break_after`
            length = sum(lasts(shift) for shift in changed["shifts"] if shift["employee"] == name)
            if sum(row["paid_minutes"] for row in found) != length - (length > rules["break_after"]) * rules["break_minutes"]:
                return "a new shift has a break though it is not longer than break_after, or none though it is"
            continue
        if len(found) != 1 or found[0]["week"] != week:
            return "a new employee doesn't have one entry, for the week of the work"
        festive = str(day) in changed["site"]["holidays"]
        if name == "newovertime":
            # kind 3 (Overtime, Extras): ten minutes beyond the limit by day are overtime and earn its percentage
            parts, over = [(rules["weekly_limit"], 0), (10, rules["overtime_percent"])], 10
        else:
            # kind 3 (Extras, Rounding): a new employee's few minutes earn the highest percentage that applies to them
            always = [rules["holiday_percent"]] if festive else [rules["overtime_percent"]] if not rules["weekly_limit"] else [0]
            parts = [(n, max(always + [rules["night_percent"]] * night)) for n, night in work[name]]
            over = 0 if festive or rules["weekly_limit"] else sum(n for n, _ in work[name])
        if found[0]["overtime_minutes"] != over or found[0]["paid_minutes"] != sum(n for n, _ in parts):
            return "a new employee's minutes are not counted as they were worked"
        if found[0]["pay"] != rounded(sum(earned(rate[name], n, percent) for n, percent in parts)):
            return "a new employee's work is not paid as the rules say"
    return None
