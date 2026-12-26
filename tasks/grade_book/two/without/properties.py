"""Properties of right answers for grade_book. Each comment gives the kind from the brief and the rule of the spec."""
from copy import deepcopy
from datetime import date, timedelta
from math import gcd

FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


# ---------------------------------------------------------------- reading the input

def _entries(data):
    return {(m["student"], m["assignment"]): m for m in data["marks"]}


def _late(assignment, mark):
    """Days late, 0 if on time or missing."""
    if mark is None:
        return 0
    return max(0, (date.fromisoformat(mark["submitted"]) - date.fromisoformat(assignment["due"])).days)


def _counted(data, entries, student, category, bonus=False):
    """[(assignment, entry or None)] that are not left out for the student."""
    found = []
    for a in data["assignments"]:
        if a["category"] == category and a["bonus"] == bonus:
            mark = entries.get((student, a["id"]))
            if not mark["excused"] if mark else a["due"] < data["as_of"]:
                found.append((a, mark))
    return found


def _given(mark):
    return mark["points"] if mark else 0


def _on_time(data, marks):
    return data["late_percent"] == 0 or not any(_late(a, m) for a, m in marks)


def _full(data, marks):
    return bool(marks) and _on_time(data, marks) and all(_given(m) == a["max"] for a, m in marks)


# ---------------------------------------------------------------- one output

def _is_tenths(value):
    return value is None or type(value) is int and 0 <= value <= 1000


def check(data, output):
    # Kind 1. Output: a list with one entry per student in the order of `students`, with exactly the keys shown.
    if not isinstance(output, list) or len(output) != len(data["students"]):
        return "not a list with one entry per student"
    ranks = {g["grade"]: n for n, g in enumerate(data["grades"])}
    entries = _entries(data)
    for student, row in zip(data["students"], output):
        if not isinstance(row, dict) or set(row) != {"student", "total", "grade", "categories"}:
            return "a student's entry has the wrong keys"
        if row["student"] != student:
            return "the students are not in the order of the input"
        # Kind 1. Output: `categories` has one entry for each category, in the order of the input.
        if not isinstance(row["categories"], list) or len(row["categories"]) != len(data["categories"]):
            return f"{student}: not one entry per category"
        for category, line in zip(data["categories"], row["categories"]):
            reason = _check_category(data, entries, student, category, line)
            if reason:
                return f"{student}, {category['name']}: {reason}"
        # Kind 1. Output: whole tenths of a percent, or null.
        if not _is_tenths(row["total"]):
            return f"{student}: total is not null or a whole number from 0 to 1000"
        # Kind 1. Grade: one of the listed grades, or null.
        if row["grade"] is not None and (not isinstance(row["grade"], str) or row["grade"] not in ranks):
            return f"{student}: not a listed grade"
        # Kind 1. Total: there is a grade only with a total, and a total only with a result.
        if (row["total"] is None) != (row["grade"] is None):
            return f"{student}: only one of total and grade is null"
        results = [line["result"] for line in row["categories"] if line["result"] is not None]
        if (row["total"] is None) != (not results):
            return f"{student}: a total without a result, or results without a total"
        if results:
            # Kind 1, bounds. Total: an average lies between the lowest and the highest result.
            if not min(results) <= row["total"] <= max(results):
                return f"{student}: the total lies outside the results"
            # Kind 1, one bound. Grade: its `from` is not above the total, and lowering only makes it worse.
            if data["grades"][ranks[row["grade"]]]["from"] * 10 > row["total"]:
                return f"{student}: the grade is better than the total allows"
    return None


def _check_category(data, entries, student, category, line):
    # Kind 1. Output: exactly the keys shown, and the category's name.
    if not isinstance(line, dict) or set(line) != {"name", "result", "dropped"} or line["name"] != category["name"]:
        return "wrong keys or name"
    # Kind 1. Category results: from 0 to 100 percent, or null.
    if not _is_tenths(line["result"]):
        return "result is not null or a whole number from 0 to 1000"
    dropped = line["dropped"]
    if not isinstance(dropped, list) or not all(isinstance(name, str) for name in dropped):
        return "dropped is not a list of ids"
    # Kind 1. Dropped marks: at most `drop`.
    if len(dropped) > category["drop"]:
        return "more than `drop` marks are dropped"
    # Kind 1. Dropped marks: only regular marks of the category that are not left out for the student.
    regular = [a["id"] for a, _ in _counted(data, entries, student, category["name"])]
    if not set(dropped) <= set(regular):
        return "something is dropped that is not a regular mark of the student in the category"
    # Kind 1. Output: ids in the order of `assignments`, without repeats.
    if dropped != [name for name in regular if name in dropped]:
        return "dropped is not in the order of the assignments, or repeats one"
    # Kind 1. Dropped marks: at least one regular mark is kept.
    if dropped and len(dropped) >= len(regular):
        return "no regular mark is kept"
    # Kind 1. Category results: a result needs a regular mark, and nothing is dropped where there is none.
    if line["result"] is not None and not regular:
        return "a result without a regular mark"
    if line["result"] is None and dropped:
        return "marks are dropped but there is no result"
    return None


# ---------------------------------------------------------------- changes

def changes(data, rng):
    made = [("same", _same(data, rng))]
    others = [("mirror", _mirror), ("late", _later), ("minimums", _minimums), ("split", _split)]
    rng.shuffle(others)
    for name, change in others:
        if len(made) < 4:
            changed = change(data, rng)
            if changed is not None and changed != data:
                made.append((name, changed))
    return made


def compare(name, data, output, changed, changed_output):
    return {"same": _compare_same, "mirror": _compare_mirror, "late": _compare_late, "minimums": _compare_minimums,
            "split": _compare_split}[name](data, output, changed, changed_output)


def _lines(row):
    return {line["name"]: line for line in row["categories"]}


def _pairs(output, changed_output):
    after = {row["student"]: row for row in changed_output}
    return [(row["student"], row, after[row["student"]]) for row in output]


def _ranks(data):
    return {g["grade"]: n for n, g in enumerate(data["grades"])}


# "same": several changes at once, none of which has an effect on a total, a grade or an old category's result.

def _same(data, rng):
    data = deepcopy(data)
    steps = (_move_points, _add_lowest, _add_category, _add_without_effect, _add_bonus_without_effect, _rewrite_entries,
             _move_due, _trade_days, _scale_weights, _scale_points, _reorder, _shift_dates)
    for step in steps:
        if rng.random() < 0.75:
            step(data, rng)
    return data


def _fresh(taken, rng):
    while True:
        name = rng.choice("abkmzAQZ") + str(rng.randint(0, 999))
        if name not in taken:
            return name


def _new_id(data, rng):
    return _fresh({a["id"] for a in data["assignments"]}, rng)


def _day(day):
    return min(LAST, max(FIRST, day)).isoformat()


def _entry(student, assignment, points, submitted, excused=False):
    return {"student": student, "assignment": assignment, "points": points, "submitted": submitted, "excused": excused}


def _move_points(data, rng):
    # Kind 2. Category results: with nothing dropped, the result depends on the sum of the points, bonus marks included.
    # Points move between a student's marks that are on time; their sum stays.
    entries = _entries(data)
    for c in data["categories"]:
        if c["drop"]:
            continue
        for s in data["students"]:
            marks = [(a, m) for bonus in (False, True) for a, m in _counted(data, entries, s, c["name"], bonus)
                     if m and _on_time(data, [(a, m)])]
            for _ in range(3 if len(marks) > 1 else 0):
                (_, giver), (a, taker) = rng.sample(marks, 2)
                points = rng.randint(0, min(giver["points"], a["max"] - taker["points"]))
                giver["points"] -= points
                taker["points"] += points


def _add_lowest(data, rng):
    # Kind 3. Dropped marks: a new mark that comes before all others in the order of dropping is dropped when `drop` is one
    # higher, and the other marks are dropped as before. A student without a regular mark is excused from it.
    entries, as_of = _entries(data), date.fromisoformat(data["as_of"])
    fitting = [c for c in data["categories"] if c["drop"] < 10 and any(
        _counted(data, entries, s, c["name"]) for s in data["students"])]
    if not fitting or len(data["assignments"]) >= 40:
        return
    c = rng.choice(fitting)
    regular = {s: _counted(data, entries, s, c["name"]) for s in data["students"]}
    percent = data["late_percent"]
    way = rng.choice(("missing", "past", "future", "late", "late"))
    halved = False
    due, submitted = as_of - timedelta(days=rng.randint(1, 9)), None
    if way == "missing":
        due = as_of - timedelta(days=1)
    elif way == "future":
        due = min(LAST, as_of + timedelta(days=rng.randint(0, 9)))
    elif way == "late" and percent:
        due, halved = as_of - timedelta(days=-(-50 // percent)), True
    if due < FIRST:
        due, halved = as_of, False
    submitted = as_of if halved else min(due, as_of)
    tops = [a["max"] for marks in regular.values() for a, _ in marks]
    for top, first in ((rng.choice([100, *tops]), rng.random() < 0.5), (100, True)):
        points = {s: _lowest_points(data, marks, top, first, 2 if halved else 1) for s, marks in regular.items() if marks}
        if None not in points.values():
            break
    name = _new_id(data, rng)
    new = {"id": name, "category": c["name"], "max": top, "due": due.isoformat(), "bonus": False}
    data["assignments"].insert(0 if first else len(data["assignments"]), new)
    for s in data["students"]:
        if s not in points:
            data["marks"].append(_entry(s, name, top, submitted.isoformat(), True))
        elif way != "missing" or due >= as_of:
            data["marks"].append(_entry(s, name, points[s], submitted.isoformat()))
    c["drop"] += 1


def _lowest_points(data, marks, top, first, divisor):
    """The most points for which a mark out of `top`, worth points / divisor, is dropped before all `marks`; else None."""
    for points in range(top, -1, -1):
        for a, m in marks:
            # never less than half of the points is left
            share, over = _given(m), a["max"] * (1 if _on_time(data, [(a, m)]) else 2)
            mine, other = points * over, share * top * divisor
            if mine > other or mine == other and (top < a["max"] or top == a["max"] and not first):
                break
        else:
            return points
    return None


def _add_category(data, rng):
    # Kind 3. Total and grade: a category without a result is not in the total and does not lower the grade.
    if len(data["categories"]) < 6:
        new = {"name": _fresh({c["name"] for c in data["categories"]}, rng), "weight": rng.randint(1, 100),
               "drop": rng.randint(0, 2), "minimum": rng.choice((0, 50, 100, 100))}
        data["categories"].insert(rng.randint(0, len(data["categories"])), new)


def _add_without_effect(data, rng):
    as_of = date.fromisoformat(data["as_of"])
    for _ in range(rng.randint(1, 3)):
        if len(data["assignments"]) >= 40:
            return
        new = {"id": _new_id(data, rng), "category": rng.choice(data["categories"])["name"], "max": rng.randint(1, 100),
               "due": data["as_of"], "bonus": False}
        if rng.random() < 0.5:
            # Kind 3. Marks: work without an entry that is due on `as_of` or later is left out.
            new["due"] = _day(as_of + timedelta(days=rng.choice((0, 0, 0, 1, 20))))
        else:
            # Kind 3. Marks: an assignment from which the student is excused is left out, whatever else its entry says.
            due = max(FIRST, as_of - timedelta(days=rng.randint(0, 20)))
            new["due"], new["bonus"] = due.isoformat(), rng.random() < 0.3
            for s in data["students"]:
                data["marks"].append(_entry(s, new["id"], rng.choice((0, new["max"], rng.randint(0, new["max"]))),
                                            rng.choice((due, as_of)).isoformat(), True))
        data["assignments"].insert(rng.randint(0, len(data["assignments"])), new)


def _add_bonus_without_effect(data, rng):
    # Kind 3. Category results: a bonus mark of 0 points adds nothing, as its `max` is not part of the sum and it is never
    # dropped. More bonus points change nothing where all regular marks are full (100 percent is the most) or where there
    # is no regular mark (no result).
    if len(data["assignments"]) >= 40:
        return
    as_of, entries = date.fromisoformat(data["as_of"]), _entries(data)
    category = rng.choice(data["categories"])["name"]
    due = max(FIRST, as_of - timedelta(days=rng.randint(0, 9)))
    new = {"id": _new_id(data, rng), "category": category, "max": rng.randint(1, 100), "due": due.isoformat(), "bonus": True}
    for s in data["students"]:
        regular = _counted(data, entries, s, category)
        if not regular or _full(data, regular):
            data["marks"].append(_entry(s, new["id"], new["max"], due.isoformat()))
        elif rng.random() < 0.5:
            data["marks"].append(_entry(s, new["id"], 0, due.isoformat()))
    data["assignments"].insert(rng.randint(0, len(data["assignments"])), new)


def _rewrite_entries(data, rng):
    entries, as_of = _entries(data), date.fromisoformat(data["as_of"])
    for a in data["assignments"]:
        due = date.fromisoformat(a["due"])
        for s in data["students"]:
            mark = entries.get((s, a["id"]))
            if mark is None:
                if rng.random() < 0.3:
                    # Kind 3. Marks: missing work that was due counts as 0 points; other work without an entry is left out,
                    # as it is for an excused student.
                    data["marks"].append(_entry(s, a["id"], 0, data["as_of"], due >= as_of))
            elif mark["excused"]:
                # Kind 3. Marks: an excused entry is left out, whatever else it says.
                mark["points"] = rng.randint(0, a["max"])
                mark["submitted"] = _day(as_of - timedelta(days=rng.randint(0, 20)))
            elif not _late(a, mark):
                # Kind 3. Marks: only work submitted after its due date is late, so on time is as good as early.
                mark["submitted"] = _day(min(due, as_of) - timedelta(days=rng.choice((0, 0, 3))))
            elif _late(a, mark) * data["late_percent"] >= 50:
                # Kind 3. Marks: the deduction is never more than half of the points, so more days change nothing here.
                mark["submitted"] = rng.choice((mark["submitted"], data["as_of"]))


def _move_due(data, rng):
    # Kind 3. Marks: work with an entry counts also when it is not due yet. If all students have one and none is late, a
    # later due date changes nothing.
    entries, as_of = _entries(data), date.fromisoformat(data["as_of"])
    for a in data["assignments"]:
        marks = [entries.get((s, a["id"])) for s in data["students"]]
        if all(m and (m["excused"] or not _late(a, m)) for m in marks) and rng.random() < 0.5:
            a["due"] = max(a["due"], _day(as_of + timedelta(days=rng.randint(0, 5))))


def _trade_days(data, rng):
    # Kind 3, a scale. Marks: `late_percent` percent for each day, so half the days at twice the percentage deduct the same.
    top = {a["id"]: a for a in data["assignments"]}
    late = [(top[m["assignment"]], m) for m in data["marks"] if not m["excused"] and _late(top[m["assignment"]], m)]
    for k in (5, 3, 2):
        if late and data["late_percent"] * k <= 100 and all(_late(a, m) % k == 0 for a, m in late):
            for a, m in late:
                m["submitted"] = (date.fromisoformat(a["due"]) + timedelta(days=_late(a, m) // k)).isoformat()
            data["late_percent"] *= k
            return


def _scale_weights(data, rng):
    # Kind 3, a scale. Total: a weighted average; the weights need not add up to 100.
    most = 100 // max(c["weight"] for c in data["categories"])
    if most > 1:
        k = rng.randint(2, most)
        for c in data["categories"]:
            c["weight"] *= k


def _scale_points(data, rng):
    # Kind 3, a scale. Marks, dropped marks and category results: with all `max` and all points of a category k times as
    # high, deductions are too, and shares, their order and the result stay.
    for c in data["categories"]:
        mine = {a["id"]: a for a in data["assignments"] if a["category"] == c["name"]}
        most = 100 // max((a["max"] for a in mine.values()), default=100)
        if most > 1:
            k = rng.randint(2, most)
            for a in mine.values():
                a["max"] *= k
            for m in data["marks"]:
                if m["assignment"] in mine:
                    m["points"] *= k


def _reorder(data, rng):
    # Kind 3, a new order. Input: `marks` is in no particular order. Output: students and categories follow the input.
    # Dropped marks: the order of the assignments matters only between equal `max` in one category.
    for key in ("marks", "students", "categories"):
        rng.shuffle(data[key])
    old = data["assignments"]
    new = rng.sample(old, len(old))
    for c in data["categories"]:
        mine = [a for a in old if a["category"] == c["name"]]
        tops = [a["max"] for a in mine if not a["bonus"]]
        if len(set(tops)) < len(tops):
            kept = iter(mine)
            new = [next(kept) if a["category"] == c["name"] else a for a in new]
    data["assignments"] = new


def _shift_dates(data, rng):
    # Kind 3, a shift. Marks: only the days between the dates matter.
    days = [data["as_of"], *(a["due"] for a in data["assignments"]), *(m["submitted"] for m in data["marks"])]
    low = (FIRST - date.fromisoformat(min(days))).days
    high = (LAST - date.fromisoformat(max(days))).days
    by = timedelta(days=rng.randint(max(low, -400), min(high, 400)))

    def moved(day):
        return (date.fromisoformat(day) + by).isoformat()

    data["as_of"] = moved(data["as_of"])
    for a in data["assignments"]:
        a["due"] = moved(a["due"])
    for m in data["marks"]:
        m["submitted"] = moved(m["submitted"])


def _compare_same(data, output, changed, changed_output):
    # Kinds 2 and 3, as said at each step of "same": totals, grades, results and the old dropped marks stay.
    old_ids = {a["id"] for a in data["assignments"]}
    old_drop = {c["name"]: c["drop"] for c in data["categories"]}
    raised = {c["name"] for c in changed["categories"] if c["drop"] != old_drop.get(c["name"], c["drop"])}
    excused = {(m["student"], m["assignment"]) for m in changed["marks"] if m["excused"]}
    lowest = None
    if raised:
        # the added mark stands first or last among the assignments of its category, with an entry for each student or none
        lowest = _added_lowest(data, changed, next(iter(raised)))
    for student, before, after in _pairs(output, changed_output):
        if (before["total"], before["grade"]) != (after["total"], after["grade"]):
            return f"{student}: total or grade changed though nothing that matters did"
        old = _lines(before)
        for line in after["categories"]:
            name = line["name"]
            if name not in old:
                if line["result"] is not None:
                    return f"{student}: the added category {name} has a result without a regular mark"
                continue
            if line["result"] != old[name]["result"]:
                return f"{student}, {name}: the result changed though nothing that matters did"
            if {i for i in line["dropped"] if i in old_ids} != set(old[name]["dropped"]):
                return f"{student}, {name}: other marks are dropped though nothing that matters changed"
            if name in raised and (student, lowest) not in excused and lowest not in line["dropped"]:
                return f"{student}, {name}: the added lowest mark {lowest} is not dropped"
    return None


def _added_lowest(data, changed, category):
    """The id of the added regular assignment of the category that counts for some student."""
    old, entries = {a["id"] for a in data["assignments"]}, _entries(changed)
    for s in changed["students"]:
        for a, _ in _counted(changed, entries, s, category):
            if a["id"] not in old:
                return a["id"]
    return None


# "mirror": every mark of a student gets the points that were missing to `max`; limits and minimums are mirrored too.

def _mirrored(data, entries, student):
    """{category: its regular marks} if nothing of the student's is dropped, late or a bonus above 0, else None."""
    found = {}
    for c in data["categories"]:
        marks = _counted(data, entries, student, c["name"])
        if c["drop"] and len(marks) > 1 or not _on_time(data, marks):
            return None
        if any(_given(m) for _, m in _counted(data, entries, student, c["name"], True)):
            return None
        if marks:
            found[c["name"]] = marks
    return found or None


def _mirror(data, rng):
    if data["grades"][0]["from"] == 100:
        return None
    changed = deepcopy(data)
    entries, any_student = _entries(changed), False
    for s in data["students"]:
        for marks in (_mirrored(changed, entries, s) or {}).values():
            any_student = True
            for a, m in marks:
                if m:
                    m["points"] = a["max"] - m["points"]
                else:
                    changed["marks"].append(_entry(s, a["id"], a["max"], a["due"]))
    if not any_student:
        return None
    limits = [100 - g["from"] for g in reversed(data["grades"][:-1])] + [0]
    for g, limit in zip(changed["grades"], limits):
        g["from"] = limit
    for c in changed["categories"]:
        c["minimum"] = 100 - c["minimum"]
    return changed


def _compare_mirror(data, output, changed, changed_output):
    entries, ranks, last = _entries(data), _ranks(data), len(data["grades"]) - 1
    limits = {g["from"] * 10 for g in data["grades"][:-1]}
    for student, before, after in _pairs(output, changed_output):
        mirrored, old, new = _mirrored(data, entries, student), _lines(before), _lines(after)
        if mirrored is None:
            # Kind 3. Nothing of this student changed but limits and minimums, which only the grade depends on.
            if before["total"] != after["total"] or before["categories"] != after["categories"]:
                return f"{student}: total or results depend on the limits, the minimums or another student"
            continue
        whole, equal = {}, 0
        for c in data["categories"]:
            name = c["name"]
            if name not in mirrored:
                if old[name] != new[name]:
                    return f"{student}, {name}: changed though none of its marks did"
                continue
            if old[name]["result"] is None or new[name]["result"] is None:
                return f"{student}, {name}: no result in spite of a regular mark"
            points = sum(_given(m) for _, m in mirrored[name])
            top = sum(a["max"] for a, _ in mirrored[name])
            # Kind 2. Category results: the points and the missing points add up to the sum of `max`, so the two results add
            # up to 100 percent. Output: an exact half is rounded up, in both, which needs a sum of `max` divisible by 16.
            both = old[name]["result"] + new[name]["result"]
            allowed = {1000} if top % 16 else {1001} if top in (16, 80, 400) and points % 2 else {1000, 1001}
            if both not in allowed:
                return f"{student}, {name}: a result and its mirror image add up to {both} tenths"
            whole[name] = 100 * points % top == 0
            equal += whole[name] and old[name]["result"] == 10 * c["minimum"]
        # Kind 2. Total: the average of mirrored results is the mirrored average, each rounded with halves up.
        if before["total"] + after["total"] not in (1000, 1001):
            return f"{student}: a total and its mirror image do not add up to 100 percent"
        # Kind 3. Grade: a total that is no limit reaches as many limits as its mirror image misses, and a result that is not
        # its minimum is below it either before or after. Each equality takes one step away. Results are exact, not rounded.
        most = last + len(mirrored) - equal
        least = most
        if before["total"] in limits:
            if len(whole) > 1:
                least -= 1
            elif all(whole.values()):
                most, least = most - 1, least - 1
        one, two = ranks[before["grade"]], ranks[after["grade"]]
        if one + two > most or last not in (one, two) and one + two < least:
            return f"{student}: the grades {before['grade']} and, mirrored, {after['grade']} do not fit together"
    return None


# "late": work is handed in later, by the same number of days for all marks of a category, or so late that half is lost.

def _later(data, rng):
    percent, as_of = data["late_percent"], date.fromisoformat(data["as_of"])
    if not percent:
        return None
    changed = deepcopy(data)
    entries, any_mark = _entries(changed), False
    for s in data["students"]:
        for c in data["categories"]:
            regular = _counted(changed, entries, s, c["name"])
            every = regular + _counted(changed, entries, s, c["name"], True)
            if not regular or rng.random() < 0.15:
                continue
            days = []
            if all(m and m["points"] for _, m in regular):
                room = min(min(50 * m["points"] // (percent * a["max"]), (as_of - date.fromisoformat(a["due"])).days)
                           - _late(a, m) for a, m in regular)
                days = [n for n in (1, 2, 3, room) if 0 < n <= room]
            enough = -(-50 // percent)
            if days and rng.random() < 0.6:
                more = rng.choice(days)
                for a, m in regular:
                    m["submitted"] = (date.fromisoformat(a["due"]) + timedelta(days=_late(a, m) + more)).isoformat()
                any_mark = True
            elif any(m for _, m in every) and all(m is None or not _late(a, m) and
                                                  (as_of - date.fromisoformat(a["due"])).days >= enough for a, m in every):
                for a, m in every:
                    if m:
                        m["submitted"] = rng.choice((as_of, date.fromisoformat(a["due"]) + timedelta(days=enough))).isoformat()
                any_mark = True
    return changed if any_mark else None


def _compare_late(data, output, changed, changed_output):
    percent, ranks = data["late_percent"], _ranks(data)
    before_entries, after_entries = _entries(data), _entries(changed)
    for student, before, after in _pairs(output, changed_output):
        old, new = _lines(before), _lines(after)
        ways, shift, weights = set(), 0, 0
        for c in data["categories"]:
            name = c["name"]
            one, two = old[name], new[name]
            if one["result"] is None or two["result"] is None:
                if one != two:
                    return f"{student}, {name}: a result comes or goes with the day of submission"
                continue
            weights += c["weight"]
            rows = [(a, m, _late(a, after_entries.get((student, a["id"]))) - _late(a, m)) for bonus in (False, True)
                    for a, m in _counted(data, before_entries, student, name, bonus)]
            more = {n for a, m, n in rows if not a["bonus"] and m}
            # Kind 3, a shift or a scale. Dropped marks: shares that all fall alike, or are all halved, keep their order.
            if one["dropped"] != two["dropped"]:
                return f"{student}, {name}: other marks are dropped though all shares fell alike"
            if not any(n for _, _, n in rows):
                ways.add("none")
                # Kind 3. Nothing in this category changed.
                if one["result"] != two["result"]:
                    return f"{student}, {name}: the result changed though none of its marks did"
            elif all(n * percent >= 50 for _, m, n in rows if m) and all(not _late(a, m) for a, m, _ in rows):
                ways.add("half")
                # Kind 3, a scale. Marks: the deduction is at most half of the points, and that much here for all marks.
                twice = 2 * two["result"] - one["result"]
                if twice < -1 or twice > 1 and one["result"] < 1000:
                    return f"{student}, {name}: half of all points is deducted, but the result is not halved"
            else:
                ways.add("shift")
                # Kind 3, a shift. Marks: each day deducts `late_percent` percent of `max`, so the result falls by that much.
                fall = 10 * percent * next(iter(more))
                shift += c["weight"] * fall
                gap = two["result"] - (one["result"] - fall)
                if gap < 0 or gap and one["result"] < 1000:
                    return f"{student}, {name}: the result does not fall by {fall} tenths"
        if before["total"] is None:
            continue
        capped = any(line["result"] == 1000 for line in before["categories"])
        if not capped and ways <= {"none", "shift"}:
            # Kind 3, a shift. Total: a weighted average falls by the weighted share of what the results fall by.
            if abs((before["total"] - after["total"]) * weights - shift) >= weights:
                return f"{student}: the total does not fall by the weight's share"
        if not capped and ways == {"half"} and abs(2 * after["total"] - before["total"]) > 1:
            # Kind 3, a scale. Total: the average of halved results is halved.
            return f"{student}: all results are halved, but not the total"
        # Kind 3. Grade: no result and no total rises, so the grade is not better.
        if ranks[after["grade"]] < ranks[before["grade"]]:
            return f"{student}: a better grade for later work"
    return None


# "minimums": other minimums.

def _minimums(data, rng):
    changed = deepcopy(data)
    zero = rng.random() < 0.6
    for c in changed["categories"]:
        c["minimum"] = 0 if zero else rng.choice((0, 100, 100, rng.randint(0, 100), min(100, c["minimum"] + 1)))
    return changed


def _is_exact(data, entries, student, category):
    """Whether the result is known to be a whole percent: full marks, or nothing dropped or late and points to match."""
    regular = _counted(data, entries, student, category["name"])
    if _full(data, regular):
        return True
    every = regular + _counted(data, entries, student, category["name"], True)
    if category["drop"] and len(regular) > 1 or not _on_time(data, every) or not regular:
        return False
    return 100 * sum(_given(m) for _, m in every) % sum(a["max"] for a, _ in regular) == 0


def _steps(data, row, exact):
    """The lowest and highest number of results below their minimum. A rounded result equal to it may be either, unless exact."""
    low = high = 0
    for c, line in zip(data["categories"], row["categories"]):
        if line["result"] is not None:
            low += line["result"] < 10 * c["minimum"]
            high += line["result"] < 10 * c["minimum"] or line["result"] == 10 * c["minimum"] and not exact[c["name"]]
    return low, high


def _compare_minimums(data, output, changed, changed_output):
    entries, ranks, last = _entries(data), _ranks(data), len(data["grades"]) - 1
    for student, before, after in _pairs(output, changed_output):
        # Kind 3. Total and category results: they don't depend on the minimums.
        if before["total"] != after["total"] or before["categories"] != after["categories"]:
            return f"{student}: total or results depend on the minimums"
        if before["total"] is None:
            continue
        # Kind 3. Grade: one step for each result below its minimum, never beyond the last grade. So the two grades differ
        # by the difference in steps, unless one is the last.
        exact = {c["name"]: _is_exact(data, entries, student, c) for c in data["categories"]}
        starts = []
        for side, row in ((data, before), (changed, after)):
            low, high = _steps(side, row, exact)
            rank = ranks[row["grade"]]
            starts.append((max(0, rank - high), last if rank == last else rank - low))
        if max(low for low, _ in starts) > min(high for _, high in starts):
            return f"{student}: the grades before and after the change of minimums do not fit the results"
    return None


# "split": the assignments of a category are shared out between it and a new one, with weights like their sums of `max`.

def _split(data, rng):
    if len(data["categories"]) > 5:
        return None
    entries = _entries(data)
    for c in rng.sample(data["categories"], len(data["categories"])):
        mine = [a for a in data["assignments"] if a["category"] == c["name"] and not a["bonus"]]
        if c["drop"] or len(mine) < 2 or not any(_splits(data, entries, s, c["name"]) for s in data["students"]):
            continue
        for _ in range(6):
            part = {a["id"] for a in rng.sample(mine, rng.randint(1, len(mine) - 1))}
            there = sum(a["max"] for a in mine if a["id"] in part)
            here = sum(a["max"] for a in mine) - there
            k = gcd(here, there)
            if max(here, there) // k <= 100:
                changed = deepcopy(data)
                new = {"name": _fresh({x["name"] for x in data["categories"]}, rng), "weight": there // k, "drop": 0,
                       "minimum": 0}
                for x in changed["categories"]:
                    if x["name"] == c["name"]:
                        x["weight"], x["minimum"] = here // k, 0
                changed["categories"].append(new)
                for a in changed["assignments"]:
                    if a["id"] in part:
                        a["category"] = new["name"]
                return changed
    return None


def _splits(data, entries, student, category):
    """Whether all regular assignments of the category count for the student, no bonus does, and no other category has any."""
    if _counted(data, entries, student, category, True):
        return False
    if any(_counted(data, entries, student, c["name"]) for c in data["categories"] if c["name"] != category):
        return False
    return len(_counted(data, entries, student, category)) == sum(
        a["category"] == category and not a["bonus"] for a in data["assignments"])


def _compare_split(data, output, changed, changed_output):
    entries, extra = _entries(data), changed["categories"][-1]["name"]
    moved = {a["id"] for a in changed["assignments"] if a["category"] == extra}
    source = next(a["category"] for a in data["assignments"] if a["id"] in moved)
    minimum = next(c["minimum"] for c in data["categories"] if c["name"] == source)
    for student, before, after in _pairs(output, changed_output):
        old, new = _lines(before), _lines(after)
        # Kind 3. Nothing changed in the other categories.
        if any(old[name] != new[name] for name in old if name != source):
            return f"{student}: a category changed though none of its marks did"
        if _splits(data, entries, student, source):
            # Kind 2. Total: weights like the sums of `max` give the sum of all points over the sum of all `max`, as before,
            # and all of it is worked out exactly.
            if before["total"] != after["total"]:
                return f"{student}: the total changed though points and weights add up to the same"
            # Kind 3. Grade: the same total and, without minimums, the same grade.
            if minimum == 0 and before["grade"] != after["grade"]:
                return f"{student}: the grade changed though the total did not"
    return None
