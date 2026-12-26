"""Properties of a right answer to the grade book. Kinds: 1 facts and bounds, 2 conserved totals, 3 known changes."""
import copy
from datetime import date, timedelta
from fractions import Fraction
from itertools import combinations

FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


# ---------------------------------------------------------------- one output

def check(data, output):
    """Why this output can't be right, or None."""
    # Kind 1, "Output": one entry per student, in the order of `students`, with exactly the keys shown.
    if type(output) is not list or len(output) != len(data["students"]):
        return "not a list with one entry per student"
    for student, row in zip(data["students"], output):
        if type(row) is not dict or set(row) != {"student", "total", "grade", "categories"}:
            return "a student's entry has the wrong keys"
        if row["student"] != student:
            return "the students are not in the order of the input"
        reason = _check_row(data, student, row)
        if reason:
            return f"{student}: {reason}"
    return None


def _check_row(data, student, row):
    entries = row["categories"]
    # Kind 1, "Output": one entry for each category, in the order of the input, with exactly the keys shown.
    if type(entries) is not list or len(entries) != len(data["categories"]):
        return "not one entry per category"
    for category, entry in zip(data["categories"], entries):
        if type(entry) is not dict or set(entry) != {"name", "result", "dropped"} or entry["name"] != category["name"]:
            return "a category's entry has the wrong keys or name"
        # Kind 1, "Category results" and "Output": a whole number of tenths, 0 to 100 percent, or null.
        if entry["result"] is not None and not _tenths(entry["result"]):
            return "a result is not a whole number from 0 to 1000"
        reason = _check_dropped(data, student, category, entry)
        if reason:
            return reason

    # Kind 1, "Output": the total is a whole number of tenths or null.
    if row["total"] is not None and not _tenths(row["total"]):
        return "the total is not a whole number from 0 to 1000"
    # Kind 1, "Total and grade": a student has both a total and a grade, or neither.
    if (row["total"] is None) != (row["grade"] is None):
        return "only one of total and grade is null"
    results = [entry["result"] for entry in entries if entry["result"] is not None]
    if row["total"] is None:
        # Kind 1, "Total and grade": only a student without any result has no total.
        return "there is a result but no total" if results else None
    # Kind 1, "Total and grade": an average lies between the lowest and the highest result.
    if not results or not min(results) <= row["total"] <= max(results):
        return "the total is not between the lowest and the highest result"
    # Kind 1, "Total and grade": the grade is one of `grades`, and its `from` is not above the total.
    limits = {grade["grade"]: grade["from"] for grade in data["grades"]}
    if type(row["grade"]) is not str or row["grade"] not in limits:
        return "the grade is not in the input"
    if limits[row["grade"]] * 10 > row["total"]:
        return "the grade starts above the total"
    return None


def _check_dropped(data, student, category, entry):
    dropped = entry["dropped"]
    if type(dropped) is not list or any(type(name) is not str for name in dropped):
        return "dropped is not a list of ids"
    # Kind 1, "Dropped marks": only regular marks of the category that count for the student, and no id twice.
    marks = _marks(data)
    counting = [a["id"] for a in _regular(data, category["name"]) if _counts(data, a, marks.get((student, a["id"])))]
    if len(set(dropped)) != len(dropped) or not set(dropped) <= set(counting):
        return "dropped holds an id twice, or one that is no regular mark of the student there"
    # Kind 1, "Output": in the order of `assignments`.
    if dropped != [name for name in counting if name in dropped]:
        return "dropped is not in the order of the assignments"
    # Kind 1, "Dropped marks": never more than `drop`, and at least one regular mark is kept.
    if len(dropped) > category["drop"] or dropped and len(dropped) >= len(counting):
        return "too many marks are dropped"
    # Kind 1, "Category results": where a mark is dropped, one is kept, so there is a result.
    if dropped and entry["result"] is None:
        return "marks are dropped but there is no result"
    return None


def _tenths(value):
    return type(value) is int and 0 <= value <= 1000


# ---------------------------------------------------------------- reading the input

def _marks(data):
    return {(mark["student"], mark["assignment"]): mark for mark in data["marks"]}


def _regular(data, name):
    return [a for a in data["assignments"] if a["category"] == name and not a["bonus"]]


def _counts(data, assignment, mark):
    """Whether the assignment is not left out for a student with this entry, or with none."""
    return assignment["due"] < data["as_of"] if mark is None else not mark["excused"]


def _late(assignment, mark):
    return max((date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days, 0)


def _day(text, days):
    """The day `days` later, as text, kept inside the allowed years."""
    return min(max(date.fromisoformat(text) + timedelta(days=days), FIRST), LAST).isoformat()


def _fresh(stem, taken):
    number = next(n for n in range(1, 1000) if f"{stem}x{n}" not in taken)
    return f"{stem}x{number}"


def _new_assignment(new, stem, category, most, due, bonus, place=None):
    """Adds an assignment and returns its id, or None if there are 40 already."""
    if len(new["assignments"]) >= 40:
        return None
    name = _fresh(stem, {a["id"] for a in new["assignments"]})
    row = {"id": name, "category": category, "max": most, "due": due, "bonus": bonus}
    new["assignments"].insert(len(new["assignments"]) if place is None else place, row)
    return name


def _new_mark(new, student, assignment, points, submitted, excused=False):
    new["marks"].append({"student": student, "assignment": assignment, "points": points,
                         "submitted": submitted, "excused": excused})


# ---------------------------------------------------------------- changes

def changes(data, rng):
    """[(name, changed input)]"""
    found = [("same", _same(data, rng))]
    halves, mirror = _halves(data, rng), _mirror(data)
    found += rng.sample([pair for pair in (("halves", halves), ("mirror", mirror)) if pair[1]],
                        1 if halves or mirror else 0)
    found.append(("minimum", _minimum(data)))
    full = _full(data)
    if full:
        found.append(("full", full))
    return found


def compare(name, data, output, changed, changed_output):
    """Why the two outputs can't both be right, or None."""
    after = {row["student"]: row for row in changed_output}
    rule = {"same": _compare_same, "halves": _compare_halves, "mirror": _compare_mirror,
            "minimum": _compare_minimum, "full": _compare_full}[name]
    for row in output:
        reason = rule(data, row, changed, after[row["student"]])
        if reason:
            return f"{name}, {row['student']}: {reason}"
    return None


def _entries(row):
    return {entry["name"]: entry for entry in row["categories"]}


# "same": steps that each leave every result, total and grade as it is.

def _same(data, rng):
    new = copy.deepcopy(data)
    _shift_days(new, rng)
    _rewrite_entries(new, rng)
    _scale_weights(new, rng)
    _scale_points(new, rng)
    if rng.random() < 0.6:
        _take_deductions(new)
    else:
        _spread_lateness(new)
    _copy_category(new, rng)
    _add_empty_category(new, rng)
    _move_to_bonus(new, rng)
    _add_left_out(new, rng)
    _reorder(new, rng)
    _add_lowest(new)
    rng.shuffle(new["marks"])
    return new


def _shift_days(new, rng):
    # Kind 3: only the days between dates matter, so shifting every date changes nothing.
    days = [new["as_of"], *(a["due"] for a in new["assignments"]), *(m["submitted"] for m in new["marks"])]
    low = max((FIRST - date.fromisoformat(min(days))).days, -400)
    high = min((LAST - date.fromisoformat(max(days))).days, 400)
    shift = rng.randint(low, high)
    new["as_of"] = _day(new["as_of"], shift)
    for assignment in new["assignments"]:
        assignment["due"] = _day(assignment["due"], shift)
    for mark in new["marks"]:
        mark["submitted"] = _day(mark["submitted"], shift)


def _rewrite_entries(new, rng):
    assignments = {a["id"]: a for a in new["assignments"]}
    kept = []
    for mark in new["marks"]:
        assignment = assignments[mark["assignment"]]
        if mark["excused"]:
            # Kind 3, "Marks": an excused assignment is left out, whatever else its entry says.
            mark["points"] = rng.randint(0, assignment["max"])
            mark["submitted"] = _day(new["as_of"], -rng.randint(0, 30))
        elif not _late(assignment, mark):
            # Kind 3, "Marks": only work submitted after its due date is late, so any day up to it is the same.
            mark["submitted"] = _day(min(assignment["due"], new["as_of"]), -rng.choice((0, 0, 1, 8)))
        # Kind 3, "Marks": missing work due before `as_of` counts as 0 points, so an entry of 0 points can go.
        if mark["excused"] or mark["points"] or assignment["due"] >= new["as_of"] or rng.random() < 0.5:
            kept.append(mark)
    before = _marks(new)
    new["marks"] = kept
    # Kind 3, the same rule the other way: missing work due before `as_of` gets an entry of 0 points.
    for student in new["students"]:
        for assignment in new["assignments"]:
            if (student, assignment["id"]) not in before and assignment["due"] < new["as_of"] and rng.random() < 0.5:
                _new_mark(new, student, assignment["id"], 0, _day(new["as_of"], -rng.randint(0, 9)))


def _scale_weights(new, rng):
    # Kind 3, "Total and grade": in a weighted average only the proportions of the weights matter.
    factor = rng.randint(1, 100 // max(c["weight"] for c in new["categories"]))
    for category in new["categories"]:
        category["weight"] *= factor


def _scale_points(new, rng):
    # Kind 3, "Marks" to "Category results": points, deductions and `max` of a whole category grow alike.
    for category in new["categories"]:
        rows = {a["id"]: a for a in new["assignments"] if a["category"] == category["name"]}
        if rows:
            factor = rng.randint(1, 100 // max(a["max"] for a in rows.values()))
            for assignment in rows.values():
                assignment["max"] *= factor
            for mark in new["marks"]:
                if mark["assignment"] in rows:
                    mark["points"] *= factor


def _take_deductions(new):
    # Kind 3, "Marks": the points of a late mark are the points after its deduction, so handing the work in on time for
    # that many points less is the same. Only where the points stay whole.
    assignments = {a["id"]: a for a in new["assignments"]}
    for mark in new["marks"]:
        assignment = assignments[mark["assignment"]]
        days = _late(assignment, mark)
        if days and not mark["excused"]:
            deduction = min(Fraction(days * new["late_percent"] * assignment["max"], 100), Fraction(mark["points"], 2))
            if deduction.denominator == 1:
                mark["points"] -= int(deduction)
                mark["submitted"] = assignment["due"]


def _spread_lateness(new):
    # Kind 3, "Marks": the deduction is per day, so twice the days at half of `late_percent` is the same.
    if new["late_percent"] % 2:
        return
    lateness = {}
    assignments = {a["id"]: a for a in new["assignments"]}
    for mark in new["marks"]:
        lateness.setdefault(mark["assignment"], []).append((_late(assignments[mark["assignment"]], mark), mark))
    longest = {name: max(days for days, _ in rows) for name, rows in lateness.items()}
    if any(date.fromisoformat(assignments[name]["due"]) - timedelta(days=days) < FIRST for name, days in longest.items()):
        return
    new["late_percent"] //= 2
    for name, rows in lateness.items():
        if longest[name]:
            due = assignments[name]["due"] = _day(assignments[name]["due"], -longest[name])
            for days, mark in rows:
                mark["submitted"] = _day(due, 2 * days)


def _copy_category(new, rng):
    # Kind 3, "Total and grade": a category's weight shared between it and an exact copy gives the same average. The copy's
    # `minimum` is 0, so it never lowers the grade.
    fitting = [i for i, c in enumerate(new["categories"]) if c["weight"] > 1
               and len(new["assignments"]) + sum(a["category"] == c["name"] for a in new["assignments"]) <= 32]
    if len(new["categories"]) > 5 or not fitting:
        return
    place = rng.choice(fitting)
    category = new["categories"][place]
    name = _fresh(f"copy{place}", {c["name"] for c in new["categories"]})
    part = rng.randint(1, category["weight"] - 1)
    category["weight"] -= part
    new["categories"].append({"name": name, "weight": part, "drop": category["drop"], "minimum": 0})
    marks = list(new["marks"])
    for number, assignment in enumerate(list(new["assignments"])):
        if assignment["category"] == category["name"]:
            twin = _new_assignment(new, f"copy{number}", name, assignment["max"], assignment["due"], assignment["bonus"])
            new["marks"] += [{**mark, "assignment": twin} for mark in marks if mark["assignment"] == assignment["id"]]


def _add_empty_category(new, rng):
    # Kind 3, "Category results" and "Total and grade": a category without regular marks has no result, even with bonus marks,
    # so it doesn't touch the total and does not lower the grade.
    if len(new["categories"]) > 5:
        return
    name = _fresh("none", {c["name"] for c in new["categories"]})
    new["categories"].append({"name": name, "weight": 100, "drop": rng.randint(0, 2), "minimum": 100})
    extra = _new_assignment(new, "bonus", name, 50, new["as_of"], True)
    away = _new_assignment(new, "away", name, 40, _day(new["as_of"], -3), False)
    _new_assignment(new, "open", name, 30, new["as_of"], False)
    for student in new["students"]:
        if extra:
            _new_mark(new, student, extra, rng.randint(1, 50), new["as_of"])
        if away:
            _new_mark(new, student, away, rng.randint(0, 40), new["as_of"], True)


def _move_to_bonus(new, rng):
    # Kind 2, "Category results": where nothing is dropped, points taken from a regular mark and given as a bonus mark leave
    # the sum of the points as it is, and the `max` of a bonus assignment is not counted.
    for category in new["categories"]:
        regular = {a["id"]: a for a in _regular(new, category["name"])}
        if category["drop"] or not regular:
            continue
        extra = _new_assignment(new, "moved", category["name"], 100, new["as_of"], True)
        if not extra:
            return
        for student in new["students"]:
            fitting = [m for m in new["marks"] if m["student"] == student and m["assignment"] in regular
                       and not m["excused"] and m["points"] and not _late(regular[m["assignment"]], m)]
            if fitting:
                mark = rng.choice(fitting)
                moved = rng.randint(1, mark["points"])
                mark["points"] -= moved
                _new_mark(new, student, extra, moved, new["as_of"])


def _add_left_out(new, rng):
    names = [c["name"] for c in new["categories"]]
    # Kind 3, "Marks": work without an entry that is due on `as_of` or later is left out, and so is excused work.
    later = _new_assignment(new, "open", rng.choice(names), rng.randint(1, 100), _day(new["as_of"], rng.choice((0, 0, 1))), False)
    if later:
        for student in new["students"]:
            if rng.random() < 0.3:
                _new_mark(new, student, later, 0, new["as_of"], True)
    # Kind 3, "Marks": an assignment from which every student is excused is left out for all.
    most = rng.randint(1, 100)
    away = _new_assignment(new, "away", rng.choice(names), most, _day(new["as_of"], -rng.randint(0, 9)), rng.random() < 0.3)
    if away:
        for student in new["students"]:
            _new_mark(new, student, away, rng.randint(0, most), new["as_of"], True)
    # Kind 3, "Dropped marks" and "Category results": a missing bonus mark adds 0 points, no `max`, and is never dropped.
    _new_assignment(new, "bonus", rng.choice(names), rng.randint(1, 100), _day(new["as_of"], -5), True)


def _reorder(new, rng):
    # Kind 3, "Output" and "Dropped marks": the order of students, categories and assignments only sets the order of the
    # output. Assignments of a category with the same `max` stay in their order, as that order can decide.
    rng.shuffle(new["students"])
    rng.shuffle(new["categories"])
    order = list(new["assignments"])
    rng.shuffle(order)
    alike = {}
    for assignment in new["assignments"]:
        alike.setdefault((assignment["category"], assignment["max"]), []).append(assignment)
    queues = {key: iter(rows) for key, rows in alike.items()}
    new["assignments"] = [next(queues[a["category"], a["max"]]) for a in order]


def _add_lowest(new):
    # Kind 3, "Dropped marks": one more regular mark that goes before all others (no higher share, no lower `max`, first in
    # `assignments`) and one more mark to drop: the new one is dropped, and nothing else changes. Half of the points given is
    # the least a late mark can have. A student without regular marks there is excused from it.
    for category in new["categories"]:
        regular = _regular(new, category["name"])
        if not regular or category["drop"] > 9:
            continue
        most = max(a["max"] for a in regular)
        due = _day(new["as_of"], -1)
        name = _new_assignment(new, "low", category["name"], most, due, False, 0)
        if not name:
            return
        category["drop"] += 1
        marks = _marks(new)
        for student in new["students"]:
            least = []
            for assignment in regular:
                mark = marks.get((student, assignment["id"]))
                if _counts(new, assignment, mark):
                    points = mark["points"] if mark else 0
                    least.append(Fraction(points, assignment["max"] * (2 if mark and _late(assignment, mark) else 1)))
            points = int(min(least) * most) if least else 0
            if points or not least or due == new["as_of"]:
                _new_mark(new, student, name, points, due, not least)


def _compare_same(data, row, changed, after):
    if (after["total"], after["grade"]) != (row["total"], row["grade"]):
        return "the total or the grade changed, though nothing that matters did"
    old, new = _entries(row), _entries(after)
    ids, drops = {a["id"] for a in data["assignments"]}, {c["name"]: c["drop"] for c in changed["categories"]}
    places = {f"copy{i}": a["id"] for i, a in enumerate(data["assignments"])}
    for category in changed["categories"]:
        name = category["name"]
        copied = name not in old and name.startswith("copy")
        if name not in old and not copied:
            if new[name]["result"] is not None or new[name]["dropped"]:
                return "a category without regular marks has a result"
            continue
        source = data["categories"][int(name[4:name.index("x")])] if copied else next(
            c for c in data["categories"] if c["name"] == name)
        before = old[source["name"]]
        if new[name]["result"] != before["result"]:
            return "a result changed, though nothing that matters did"
        added = [i for i in new[name]["dropped"] if i not in ids and i.startswith("low")]
        others = [i for i in new[name]["dropped"] if i not in added]
        if copied:
            others = [places.get(i.split("x")[0]) for i in others]
        if len(added) != (drops[name] - source["drop"] if before["result"] is not None else 0):
            return "the added lowest mark is not the one more that is dropped"
        if len(others) != len(before["dropped"]) or set(others) != set(before["dropped"]):
            return "other marks are dropped, though nothing that matters changed"
    return None


def _halves(data, rng):
    # Kind 3, "Category results" and "Total and grade": a category in which nothing is dropped is cut into two with the same sum
    # of `max` and half of the weight each. The average of the two is the old result, so the total stays.
    if len(data["categories"]) > 5:
        return None
    marks, fitting = _marks(data), []
    double = all(c["weight"] <= 50 for c in data["categories"])
    for place, category in enumerate(data["categories"]):
        rows = [a for a in data["assignments"] if a["category"] == category["name"]]
        if category["drop"] or not 2 <= len(rows) <= 10 or any(a["bonus"] for a in rows) or category["weight"] % 2 and not double:
            continue
        if any(len({_counts(data, a, marks.get((s, a["id"]))) for a in rows}) > 1 for s in data["students"]):
            continue
        cuts = [part for size in range(1, len(rows)) for part in combinations(rows, size)
                if 2 * sum(a["max"] for a in part) == sum(a["max"] for a in rows)]
        if cuts:
            fitting.append((place, cuts))
    if not fitting:
        return None
    place, cuts = rng.choice(fitting)
    moved = {a["id"] for a in rng.choice(cuts)}
    new = copy.deepcopy(data)
    if new["categories"][place]["weight"] % 2:
        for category in new["categories"]:
            category["weight"] *= 2
    category = new["categories"][place]
    category["weight"] //= 2
    name = _fresh("half", {c["name"] for c in new["categories"]})
    new["categories"].append({**category, "name": name})
    for assignment in new["assignments"]:
        if assignment["id"] in moved:
            assignment["category"] = name
    return new


def _compare_halves(data, row, changed, after):
    if after["total"] != row["total"]:
        return "the total changed when a category was cut into two equal halves"
    return None


def _open_to_mirror(data, marks, student, category):
    """Whether nothing is dropped, deducted or given as a bonus for the student in the category."""
    for assignment in data["assignments"]:
        mark = marks.get((student, assignment["id"]))
        if assignment["category"] == category["name"] and mark and not mark["excused"] and mark["points"]:
            if assignment["bonus"] or data["late_percent"] and _late(assignment, mark):
                return False
    return not category["drop"]


def _mirror(data):
    # Kind 2, "Category results" and "Total and grade": where nothing is dropped, deducted or given as a bonus, the points and
    # the points that are missing add up to `max`, so the two results add up to 100 percent, and so do the two totals.
    marks = _marks(data)
    if not any(_open_to_mirror(data, marks, s, c) and _regular(data, c["name"])
               for s in data["students"] for c in data["categories"]):
        return None
    new = copy.deepcopy(data)
    new["marks"] = []
    for student in data["students"]:
        for assignment in data["assignments"]:
            mark = marks.get((student, assignment["id"]))
            if mark and mark["excused"]:
                new["marks"].append(dict(mark))
            elif _counts(data, assignment, mark):
                points = 0 if assignment["bonus"] else assignment["max"] - (mark["points"] if mark else 0)
                _new_mark(new, student, assignment["id"], points, min(assignment["due"], data["as_of"]))
    return new


def _compare_mirror(data, row, changed, after):
    marks, new, every = _marks(data), _entries(after), True
    for category, entry in zip(data["categories"], row["categories"]):
        other = new[category["name"]]["result"]
        if (entry["result"] is None) != (other is None):
            return "a result came or went, though the same marks count"
        if entry["result"] is None:
            continue
        if not _open_to_mirror(data, marks, row["student"], category):
            every = False
        # An exact half is rounded up on both sides, which makes 1001.
        elif entry["result"] + other not in (1000, 1001):
            return "the results for the points and for the missing points don't add up to 100 percent"
    if every and row["total"] is not None and row["total"] + after["total"] not in (1000, 1001):
        return "the totals for the points and for the missing points don't add up to 100 percent"
    return None


def _minimum(data):
    # Kind 3, "Total and grade": each category whose result is below its `minimum` lowers the grade by one step, never beyond
    # the last. Without any `minimum` the grade is that many steps better. If there was none, every `minimum` becomes 100.
    new = copy.deepcopy(data)
    value = 0 if any(c["minimum"] for c in data["categories"]) else 100
    for category in new["categories"]:
        category["minimum"] = value
    return new


def _compare_minimum(data, row, changed, after):
    if after["total"] != row["total"] or after["categories"] != row["categories"]:
        return "`minimum` changed more than the grade"
    if row["total"] is None:
        return None
    order = [grade["grade"] for grade in data["grades"]]
    free, bound, categories = after, row, data["categories"]
    if not any(c["minimum"] for c in categories):
        free, bound, categories = row, after, changed["categories"]
    results = [(e["result"], c["minimum"] * 10) for c, e in zip(categories, row["categories"]) if e["result"] is not None]
    # A result that is rounded to its `minimum` may be just below it.
    fewest = sum(result < least for result, least in results)
    most = sum(result <= least for result, least in results if least)
    start, end = order.index(free["grade"]), order.index(bound["grade"])
    if not min(start + fewest, len(order) - 1) <= end <= min(start + most, len(order) - 1):
        return "the grade is not lowered by one step for each result below its `minimum`"
    return None


def _full(data):
    # Kind 3, "Category results" and "Total and grade": bonus marks worth all of a category's `max` lift each result to 100
    # percent and no further, and the total with it. That is not below any `minimum` or `from`, so the grade rises to the best.
    new = copy.deepcopy(data)
    for category in new["categories"]:
        needed = sum(a["max"] for a in _regular(data, category["name"]))
        for _ in range(-(-needed // 100)):
            extra = _new_assignment(new, "bonus", category["name"], 100, new["as_of"], True)
            if not extra:
                return None
            for student in new["students"]:
                _new_mark(new, student, extra, 100, new["as_of"])
        category["minimum"] = 100
    if len(new["grades"]) > 1:
        new["grades"][0]["from"] = 100
    return new


def _compare_full(data, row, changed, after):
    for old, new in zip(row["categories"], after["categories"]):
        if new["dropped"] != old["dropped"]:
            return "bonus marks changed what is dropped"
        if new["result"] != (None if old["result"] is None else 1000):
            return "bonus marks worth all of `max` don't lift the result to 100 percent"
    if row["total"] is not None and (after["total"], after["grade"]) != (1000, data["grades"][0]["grade"]):
        return "with every result lifted to 100 percent, the total or the grade is not the best"
    return None
