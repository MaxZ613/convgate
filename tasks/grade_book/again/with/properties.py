"""What must hold for every right output of the grade book, without a reference answer.

The kinds are those of the brief: 1 a fact about the output, 2 a conserved total, 3 the effect of a known change.
"""
from copy import deepcopy
from datetime import date, timedelta
from fractions import Fraction
from math import floor, gcd

FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


# ---- facts about one output

def check(data, output):
    """Why `output` can't be right, or None."""
    return _shape(data, output) or next(
        (f"{entry['student']}: {reason}" for entry in output for rule in (_dropped, _numbers, _grade, _limit)
         if (reason := rule(data, entry))), None) or _order_of_grades(data, output)


def _shape(data, output):
    # Kind 1, "Output": the keys, types, order and length, results from 0 to 100 percent, grades that are listed.
    if type(output) is not list or len(output) != len(data["students"]):
        return "not a list with one entry per student"
    letters = [row["grade"] for row in data["grades"]]
    for student, entry in zip(data["students"], output):
        if type(entry) is not dict or set(entry) != {"student", "total", "grade", "categories"}:
            return "an entry without exactly the keys shown"
        if entry["student"] != student:
            return "the students are not in the order of the input"
        if type(entry["categories"]) is not list or len(entry["categories"]) != len(data["categories"]):
            return "not one entry for each category"
        for category, row in zip(data["categories"], entry["categories"]):
            if type(row) is not dict or set(row) != {"name", "result", "dropped"}:
                return "a category entry without exactly the keys shown"
            if row["name"] != category["name"]:
                return "the categories are not in the order of the input"
            if not _tenths(row["result"]):
                return "a result that is not null or a whole number from 0 to 1000"
            if type(row["dropped"]) is not list or not all(type(name) is str for name in row["dropped"]):
                return "dropped is not a list of ids"
        if not _tenths(entry["total"]):
            return "a total that is not null or a whole number from 0 to 1000"
        if entry["grade"] is not None and (type(entry["grade"]) is not str or entry["grade"] not in letters):
            return "a grade that is not listed"
    return None


def _tenths(value):
    return value is None or type(value) is int and 0 <= value <= 1000


def _dropped(data, entry):
    # Kind 1, "Dropped marks": only regular assignments of the category from which the student is not excused, in the
    # order of `assignments`, at most `drop` of them, and one regular mark is kept.
    excused = {mark["assignment"] for mark in data["marks"] if mark["student"] == entry["student"] and mark["excused"]}
    for category, row in zip(data["categories"], entry["categories"]):
        able = [a["id"] for a in data["assignments"]
                if a["category"] == category["name"] and not a["bonus"] and a["id"] not in excused]
        if row["dropped"] != [name for name in able if name in row["dropped"]]:
            return "dropped has an id that can't be dropped, a repeat or the wrong order"
        if len(row["dropped"]) > category["drop"] or row["dropped"] and len(row["dropped"]) >= len(able):
            return "too many marks are dropped"
        if row["result"] is None and row["dropped"]:
            return "marks are dropped in a category without a result"
    return None


def _numbers(data, entry):
    # Kind 1, "Total and grade": an average lies between the lowest and the highest result; without a total there is no
    # grade, and the other way round.
    results = [row["result"] for row in entry["categories"] if row["result"] is not None]
    if (entry["total"] is None) != (entry["grade"] is None):
        return "a total without a grade or a grade without a total"
    if entry["total"] is not None and not results:
        return "a total without any result"
    if results and (entry["total"] is None or not min(results) <= entry["total"] <= max(results)):
        return "the total is not between the lowest and the highest result"
    return None


def _grade(data, entry):
    # Kind 1, "Total and grade": the `from` of the grade is never above the total, as grades are only ever lowered.
    if entry["grade"] is not None and 10 * data["grades"][_place(data, entry)]["from"] > entry["total"]:
        return "the grade needs a higher total"
    return None


def _limit(data, entry):
    # Kind 1, "Total and grade": with one result, that result is the total. If its `minimum` is also the `from` of a
    # grade, the next worse grade can't come out: at the limit or above it is too low, and below the limit the
    # grade is lowered further. The last grade is left out, because nothing is lowered beyond it.
    counted = [c for c, row in zip(data["categories"], entry["categories"]) if row["result"] is not None]
    limits = [row["from"] for row in data["grades"]]
    if len(counted) == 1 and counted[0]["minimum"] in limits:
        place = limits.index(counted[0]["minimum"]) + 1
        if place < len(limits) - 1 and _place(data, entry) == place:
            return "the grade fits neither a result below the minimum nor one that reaches it"
    return None


def _order_of_grades(data, output):
    # Kind 1, "Total and grade": if no minimum can lower a grade, a higher total never has a worse grade.
    if any(category["minimum"] for category in data["categories"]):
        return None
    rows = sorted((entry["total"], -_place(data, entry)) for entry in output if entry["total"] is not None)
    if any(low[0] < high[0] and low[1] > high[1] for low, high in zip(rows, rows[1:])):
        return "a higher total has a worse grade"
    return None


def _place(data, entry):
    return [row["grade"] for row in data["grades"]].index(entry["grade"])


# ---- changes of the input

def changes(data, rng):
    """Up to four (name, changed input), each made from a copy."""
    found = []
    for name in rng.sample(sorted(CHANGES), len(CHANGES)):
        changed = CHANGES[name][0](deepcopy(data), rng)
        if changed is not None:
            found.append((name, changed))
        if len(found) == 4:
            break
    return found


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    if reason := check(data, output):
        return f"before the change: {reason}"
    after = {entry["student"]: entry for entry in changed_output}
    for entry in output:
        if reason := CHANGES[name][1](data, entry, changed, after[entry["student"]]):
            return f"{name}, {entry['student']}: {reason}"
    return None


def _day(text):
    return date.fromisoformat(text)


def _new(taken, stem):
    """A name that is not in use."""
    return next(name for n in range(1000) if (name := f"{stem}{n}") not in taken)


def _add_assignment(data, category, top, due, bonus, first=False):
    assignment = {"id": _new({a["id"] for a in data["assignments"]}, "new"), "category": category, "max": top, "due": due,
                  "bonus": bonus}
    data["assignments"].insert(0 if first else len(data["assignments"]), assignment)
    return assignment["id"]


def _add_mark(data, student, assignment, points, submitted, excused=False):
    data["marks"].append({"student": student, "assignment": assignment, "points": points, "submitted": submitted,
                          "excused": excused})


def _regular(data, student, category):
    """The regular assignments of a category that are not left out for the student."""
    marks = {mark["assignment"]: mark for mark in data["marks"] if mark["student"] == student}
    return [a for a in data["assignments"] if a["category"] == category and not a["bonus"]
            and (not marks[a["id"]]["excused"] if a["id"] in marks else a["due"] < data["as_of"])]


def _rows(entry):
    return {row["name"]: row for row in entry["categories"]}


def _same(entry, after, fields=("total", "grade")):
    """Whether the fields and all categories of `entry` are as before. Added categories are not looked at."""
    rows = _rows(after)
    for field in fields:
        if entry[field] != after[field]:
            return f"the {field} changed"
    for row in entry["categories"]:
        if rows[row["name"]] != row:
            return f"category {row['name']} changed"
    return None


# Kind 3, no effect on any result. The rules, in the order of the code:
# - "Marks": late work is worth its points after the deduction, so it equals work in time with those points;
# - "Marks": days before the due date don't count;
# - "Marks": missing work due before `as_of` equals a mark of 0 points, and other missing work equals being excused;
# - "Marks": the rest of an excused entry doesn't matter;
# - "Category results": points and `max` of a whole category times the same number leave every share as it is;
# - "Category results": the `max` of a bonus assignment is not used (but for late work);
# - "Total and grade": only the proportions of the weights matter;
# - "Marks": an assignment due on `as_of` without marks is left out;
# - "Category results": a category with only bonus marks has no result, and so no effect;
# - "Input" and "Output": the order of marks, students and categories only sets the order of the output;
# - "Marks": only differences between days matter, so all days can move together.
def _rewrite(data, rng):
    tops = {a["id"]: a for a in data["assignments"]}
    marks = []
    for mark in data["marks"]:
        assignment = tops[mark["assignment"]]
        due, days = assignment["due"], (_day(mark["submitted"]) - _day(assignment["due"])).days
        if mark["excused"]:
            if due >= data["as_of"] and rng.random() < 0.5:
                continue
            mark["points"], mark["submitted"] = rng.choice((0, assignment["max"])), data["as_of"]
        elif days > 0:
            deduction = min(Fraction(days * data["late_percent"] * assignment["max"], 100), Fraction(mark["points"], 2))
            if deduction.denominator == 1:
                mark["points"], mark["submitted"] = mark["points"] - int(deduction), due
        elif rng.random() < 0.5:
            mark["submitted"] = min(due, data["as_of"])
        else:
            mark["submitted"] = max(FIRST, _day(mark["submitted"]) - timedelta(days=rng.randint(1, 9))).isoformat()
        if mark["points"] == 0 and not mark["excused"] and due < data["as_of"] and rng.random() < 0.5:
            continue
        marks.append(mark)
    had = {(mark["student"], mark["assignment"]) for mark in data["marks"]}
    data["marks"] = marks
    for student in data["students"]:
        for assignment in data["assignments"]:
            if (student, assignment["id"]) not in had and rng.random() < 0.7:
                _add_mark(data, student, assignment["id"], 0, data["as_of"], assignment["due"] >= data["as_of"])

    for category in data["categories"]:
        own = {a["id"]: a for a in data["assignments"] if a["category"] == category["name"]}
        times = rng.randint(1, 100 // max((a["max"] for a in own.values()), default=100))
        for assignment in own.values():
            assignment["max"] *= times
        for mark in data["marks"]:
            if mark["assignment"] in own:
                mark["points"] *= times
    for assignment in data["assignments"]:
        own = [mark for mark in data["marks"] if mark["assignment"] == assignment["id"]]
        if assignment["bonus"] and not any(m["submitted"] > assignment["due"] and not m["excused"] for m in own):
            lowest = max([1, *(mark["points"] for mark in own)])
            assignment["max"] = 100 if assignment["max"] < 60 else lowest

    weights = [category["weight"] for category in data["categories"]]
    down = gcd(*weights)
    times = rng.randint(1, 100 // (max(weights) // down))
    for category in data["categories"]:
        category["weight"] = category["weight"] // down * times

    if len(data["assignments"]) < 40:
        _add_assignment(data, rng.choice(data["categories"])["name"], 100, data["as_of"], False, rng.random() < 0.5)
    if len(data["categories"]) < 6:
        name = _new({category["name"] for category in data["categories"]}, "none")
        data["categories"].append({"name": name, "weight": 100, "drop": 0, "minimum": 100})
        if len(data["assignments"]) < 40:
            bonus = _add_assignment(data, name, 10, data["as_of"], True)
            for student in data["students"]:
                _add_mark(data, student, bonus, 10, data["as_of"])

    rng.shuffle(data["marks"])
    rng.shuffle(data["students"])
    rng.shuffle(data["categories"])
    names = [category["name"] for category in data["categories"]]
    data["assignments"].sort(key=lambda a: names.index(a["category"]))

    days = [_day(data["as_of"]), *(_day(a["due"]) for a in data["assignments"]),
            *(_day(mark["submitted"]) for mark in data["marks"])]
    low, high = max(-800, (FIRST - min(days)).days), min(800, (LAST - max(days)).days)
    move = timedelta(days=rng.randint(low, high))
    data["as_of"] = (_day(data["as_of"]) + move).isoformat()
    for assignment in data["assignments"]:
        assignment["due"] = (_day(assignment["due"]) + move).isoformat()
    for mark in data["marks"]:
        mark["submitted"] = (_day(mark["submitted"]) + move).isoformat()
    return data


def _rewritten(data, entry, changed, after):
    known = {row["name"] for row in entry["categories"]}
    if any(row["result"] is not None for row in after["categories"] if row["name"] not in known):
        return "a category without regular marks has a result"
    return _same(entry, after)


# Kind 3, "Marks" and "Total and grade": a student who is excused from everything outside one category keeps the result of
# that category, has no other result, and so has that result as the total. Which category is kept goes round
# with the students. Grades with other limits are added, which can change only the grade; it is not compared.
def _keep_one(data, rng):
    if len(data["categories"]) == 1 and not data["assignments"]:
        return None
    names, start = [category["name"] for category in data["categories"]], rng.randrange(len(data["categories"]))
    kept = {student: names[(start + n) % len(names)] for n, student in enumerate(data["students"])}
    where = {a["id"]: a["category"] for a in data["assignments"]}
    data["marks"] = [mark for mark in data["marks"] if where[mark["assignment"]] == kept[mark["student"]]]
    for student in data["students"]:
        for name, category in where.items():
            if category != kept[student]:
                _add_mark(data, student, name, 0, data["as_of"], True)
    minimums = [category["minimum"] for category in data["categories"]]
    for limit in [*minimums, *(minimum // 2 for minimum in minimums)]:
        if len(data["grades"]) < 10 and limit not in [row["from"] for row in data["grades"]]:
            data["grades"].append({"grade": _new({row["grade"] for row in data["grades"]}, "g"), "from": limit})
    data["grades"].sort(key=lambda row: -row["from"])
    return data


def _kept_one(data, entry, changed, after):
    where = {a["id"]: a["category"] for a in changed["assignments"]}
    out = {where[m["assignment"]] for m in changed["marks"] if m["student"] == entry["student"] and m["excused"]}
    inside = {where[a["id"]] for a in changed["assignments"]} - {
        c for c in out if all(any(m["student"] == entry["student"] and m["assignment"] == a["id"] and m["excused"]
                                  for m in changed["marks"]) for a in changed["assignments"] if a["category"] == c)}
    before, results = _rows(entry), []
    for row in after["categories"]:
        if row["name"] in inside:
            if row != before[row["name"]]:
                return f"category {row['name']} changed"
            results.append(row["result"])
        elif row["result"] is not None:
            return "a category from which the student is excused has a result"
    if after["total"] != next((result for result in results if result is not None), None):
        return "the total is not the only result"
    return None


# Kinds 2 and 3, "Category results" and "Total and grade": a category without drops and bonus work is cut into one category
# for each assignment, weighted by its `max`, and the others are taken away. The points and the sum of `max` are conserved,
# so the total is the result that the category had.
def _split(data, rng):
    fits = []
    for category in data["categories"]:
        own = [a for a in data["assignments"] if a["category"] == category["name"]]
        if category["drop"] == 0 and 2 <= len(own) <= 6 and not any(a["bonus"] for a in own):
            fits.append(own)
    if not fits:
        return None
    own = rng.choice(fits)
    old = own[0]["category"]
    data["assignments"] = own
    data["marks"] = [mark for mark in data["marks"] if mark["assignment"] in {a["id"] for a in own}]
    data["categories"] = []
    for n, assignment in enumerate(own):
        assignment["category"] = old if n == 0 else _new({c["name"] for c in data["categories"]} | {old}, "part")
        data["categories"].append({"name": assignment["category"], "weight": assignment["max"], "drop": 0, "minimum": 0})
    return data


def _was_split(data, entry, changed, after):
    if after["total"] != _rows(entry)[changed["categories"][0]["name"]]["result"]:
        return "the total of the parts is not the result of the whole category"
    return None


# Kind 3, "Category results": extra bonus points raise a result by those points over the sum of `max` of the regular marks
# left, up to 100 percent. They change nothing that is dropped, and give no result to a category without regular marks.
def _bonus(data, rng):
    if len(data["assignments"]) + len(data["categories"]) > 40:
        return None
    for category in data["categories"]:
        new = _add_assignment(data, category["name"], 100, data["as_of"], True, rng.random() < 0.5)
        for student in data["students"]:
            tops = sorted(a["max"] for a in _regular(data, student, category["name"]))
            some = sum(tops[:max(1, len(tops) - category["drop"])]) or 1
            points = some // gcd(some, 1000)
            _add_mark(data, student, new, points if points <= 100 else rng.randint(1, 20), data["as_of"])
    return data


def _with_bonus(data, entry, changed, after):
    old = {a["id"] for a in data["assignments"]}
    new = {a["id"]: a["category"] for a in changed["assignments"] if a["id"] not in old}
    points = {new[mark["assignment"]]: mark["points"] for mark in changed["marks"]
              if mark["student"] == entry["student"] and mark["assignment"] in new}
    rows = _rows(after)
    for row in entry["categories"]:
        now = rows[row["name"]]
        if now["dropped"] != row["dropped"]:
            return "a bonus mark changed what is dropped"
        if row["result"] is None or now["result"] is None:
            if now["result"] != row["result"]:
                return "a bonus mark made or removed a result"
            continue
        left = sum(a["max"] for a in _regular(data, entry["student"], row["name"]) if a["id"] not in row["dropped"])
        if not left:
            return "a result without regular marks"
        rise = Fraction(1000 * points[row["name"]], left)
        low, high = row["result"] + floor(rise), row["result"] - floor(-rise)
        if not min(low, 1000) <= now["result"] <= min(high, 1000):
            return "a result did not rise by the bonus points"
    if entry["total"] is not None and after["total"] < entry["total"]:
        return "the total fell with more points"
    return None


# Kind 3, "Dropped marks": a mark of 0 out of 100 that comes first in `assignments` is dropped before all others, so with
# `drop` raised by one it is dropped in addition and nothing else changes. Students without regular marks are excused.
def _zero(data, rng):
    yesterday = _day(data["as_of"]) - timedelta(days=1)
    fits = [category for category in data["categories"] if category["drop"] < 10]
    if yesterday < FIRST or not fits or len(data["assignments"]) + len(fits) > 40:
        return None
    for category in fits:
        without = [s for s in data["students"] if not _regular(data, s, category["name"])]
        new = _add_assignment(data, category["name"], 100, yesterday.isoformat(), False, True)
        category["drop"] += 1
        for student in data["students"]:
            if student in without or rng.random() < 0.5:
                _add_mark(data, student, new, 0, yesterday.isoformat(), student in without)
    return data


def _with_zero(data, entry, changed, after):
    old = {a["id"] for a in data["assignments"]}
    new = {a["category"]: a["id"] for a in changed["assignments"] if a["id"] not in old}
    out = {m["assignment"] for m in changed["marks"] if m["student"] == entry["student"] and m["excused"]}
    rows = []
    for row in entry["categories"]:
        name = new.get(row["name"])
        rows.append({**row, "dropped": ([] if name is None or name in out else [name]) + row["dropped"]})
    return _same({**entry, "categories": rows}, after)


# Kind 3, "Dropped marks": marks are compared by their share, and the higher `max` goes first between equal shares. So a
# dropped mark stays dropped if its points and its `max` are multiplied by the same number, and nothing else changes.
def _enlarge(data, rng):
    found = False
    for category in data["categories"]:
        fits = [a for a in data["assignments"]
                if a["category"] == category["name"] and not a["bonus"] and a["max"] <= 50]
        if not category["drop"] or not fits:
            continue
        points = {a["id"]: 0 for a in fits}
        for mark in data["marks"]:
            if mark["assignment"] in points:
                points[mark["assignment"]] += mark["points"]
        fits.sort(key=lambda a: Fraction(points[a["id"]], a["max"]))
        assignment = rng.choice(fits[:3])
        times = 100 // assignment["max"]
        assignment["max"] *= times
        for mark in data["marks"]:
            if mark["assignment"] == assignment["id"]:
                mark["points"] *= times
        found = True
    return data if found else None


def _enlarged(data, entry, changed, after):
    rows, all_same = _rows(after), True
    sizes = {a["id"]: a["max"] for a in changed["assignments"]}
    for row in entry["categories"]:
        larger = {a["id"] for a in _regular(data, entry["student"], row["name"]) if sizes[a["id"]] != a["max"]}
        if not larger <= set(row["dropped"]):
            all_same = False
        elif rows[row["name"]] != row:
            return f"category {row['name']} changed with the size of a dropped mark"
    return _same(entry, after) if all_same else None


# Kind 3, "Total and grade": a new category in which everyone has 100 percent, or 0 percent, moves the average towards that
# by its weight and leaves the other results. 100 percent is not below a minimum of 100, so the grade can't get worse;
# 0 percent is below a minimum of 1, so the grade gets worse by a step or more, up to the last one.
def _add_result(data, rng):
    yesterday = _day(data["as_of"]) - timedelta(days=1)
    if len(data["categories"]) == 6 or len(data["assignments"]) == 40 or yesterday < FIRST:
        return None
    full = rng.random() < 0.5
    name = _new({category["name"] for category in data["categories"]}, "more")
    data["categories"].append({"name": name, "weight": rng.choice((1, 2, 5, 30, 100)), "drop": rng.choice((0, 2)),
                               "minimum": 100 if full else 1})
    new = _add_assignment(data, name, 20, yesterday.isoformat(), False)
    for student in data["students"]:
        if full:
            _add_mark(data, student, new, 20, yesterday.isoformat())
    return data


def _added_result(data, entry, changed, after):
    new = changed["categories"][-1]
    result = 1000 if new["minimum"] == 100 else 0
    if reason := _same(entry, after, ()):
        return reason
    if after["categories"][-1]["result"] != result or after["total"] is None:
        return "the added category has the wrong result, or there is no total"
    last, now = len(data["grades"]) - 1, _place(changed, after)
    if entry["total"] is None:
        if after["total"] != result or now != (0 if result else last):
            return "the only result does not set the total and the grade"
        return None
    weight = sum(c["weight"] for c, row in zip(data["categories"], entry["categories"]) if row["result"] is not None)
    half = Fraction(1, 2)
    low, high = (floor((max(0, min(1000, entry["total"] + slack)) * weight + result * new["weight"])
                       / (weight + new["weight"]) + half) for slack in (-half, half))
    if not low <= after["total"] <= high:
        return "the total did not move by the weight of the added category"
    before = _place(data, entry)
    if result and now > before:
        return "a result of 100 percent made the grade worse"
    if not result and now < min(before + 1, last):
        return "a result of 0 percent below its minimum did not lower the grade"
    return None


# Kind 3, "Total and grade": without minimums, only the lowering of the grade goes away, which is one step for each category
# below its minimum and never beyond the last grade. A result that is shown equal to its minimum may be just below it.
def _no_minimum(data, rng):
    if not any(category["minimum"] for category in data["categories"]):
        return None
    for category in data["categories"]:
        category["minimum"] = 0
    return data


def _without_minimum(data, entry, changed, after):
    if reason := _same(entry, after, ("total",)):
        return reason
    if entry["total"] is None:
        return None
    pairs = [(row["result"], 10 * category["minimum"]) for category, row in zip(data["categories"], entry["categories"])
             if row["result"] is not None and category["minimum"]]
    last, now, high = len(data["grades"]) - 1, _place(data, entry), _place(changed, after)
    fewest, most = sum(a < b for a, b in pairs), sum(a <= b for a, b in pairs)
    if not min(high + fewest, last) <= now <= min(high + most, last):
        return "the grade was not lowered by one step for each category below its minimum"
    return None


CHANGES = {
    "the same marks written differently": (_rewrite, _rewritten),
    "excused from all but one category": (_keep_one, _kept_one),
    "a category cut into its assignments": (_split, _was_split),
    "more bonus points": (_bonus, _with_bonus),
    "one more zero and one more drop": (_zero, _with_zero),
    "a larger scale for one assignment": (_enlarge, _enlarged),
    "one more category": (_add_result, _added_result),
    "no minimums": (_no_minimum, _without_minimum),
}
