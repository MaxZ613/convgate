"""Properties for grade_book. The number in each comment is the kind of property."""
import copy
from datetime import date, timedelta
from fractions import Fraction
from math import gcd

CHANGES_PER_INPUT = 5


# ---- facts about one output

def check(data, output):
    # 1, "Output": a list with one entry per student, in the order of `students`, with exactly the keys shown.
    if type(output) is not list or len(output) != len(data["students"]):
        return "not a list with one entry per student"
    entries = _entries(data)
    for student, row in zip(data["students"], output):
        if type(row) is not dict or set(row) != {"student", "total", "grade", "categories"}:
            return "an entry does not have the right keys"
        if row["student"] != student:
            return "the students are not in the order of the input"
        if type(row["categories"]) is not list or len(row["categories"]) != len(data["categories"]):
            return "not one category entry per category"
        for category, line in zip(data["categories"], row["categories"]):
            if reason := _check_line(data, entries, student, category, line):
                return f"{student}, {category['name']}: {reason}"
        if reason := _check_total(data, row):
            return f"{student}: {reason}"
    return None


def _check_line(data, entries, student, category, line):
    # 1, "Output": the keys, the order of the categories, the types.
    if type(line) is not dict or set(line) != {"name", "result", "dropped"} or line["name"] != category["name"]:
        return "wrong keys or name"
    result, dropped = line["result"], line["dropped"]
    # 1, "Category results": a result is from 0 to 100 percent.
    if result is not None and (type(result) is not int or not 0 <= result <= 1000):
        return "the result is not a whole number from 0 to 1000"
    if type(dropped) is not list or not all(type(name) is str for name in dropped):
        return "dropped is not a list of ids"
    # 1, "Dropped marks" and "Output": ids of regular assignments of the category, in their order, none twice.
    regular = [a["id"] for a in data["assignments"] if a["category"] == category["name"] and not a["bonus"]]
    if dropped != [name for name in regular if name in dropped]:
        return "dropped does not hold regular assignments of the category in their order"
    # 1, "Dropped marks": at most `drop` are dropped, and at least one regular mark is kept.
    if len(dropped) > category["drop"]:
        return "more marks dropped than allowed"
    if dropped and (len(dropped) == len(regular) or result is None):
        return "no regular mark is kept"
    # 1, "Marks": an assignment that is left out has no mark to drop.
    counted = _counted(data, entries, student, category["name"])
    if any(name not in counted for name in dropped):
        return "an assignment that is left out is dropped"
    # 1, "Category results": no result without regular assignments, and a result if there is a regular mark.
    if result is not None and not regular:
        return "a result without regular assignments"
    if result is None and any((student, name) in entries and not entries[student, name]["excused"] for name in regular):
        return "no result in spite of a regular mark"
    return None


def _check_total(data, row):
    total, grade = row["total"], row["grade"]
    results = [line["result"] for line in row["categories"] if line["result"] is not None]
    # 1, "Total and grade": no total and no grade exactly when no category has a result.
    if not results:
        return None if total is None and grade is None else "a total or grade without results"
    if type(total) is not int:
        return "the total is not a whole number"
    # 1, "Total and grade": an average lies between the lowest and the highest result.
    if not min(results) <= total <= max(results):
        return "the total is outside the range of the results"
    # 1, "Total and grade": the grade is one of the list, and its `from` is not above the total.
    limits = {g["grade"]: g["from"] for g in data["grades"]}
    if type(grade) is not str or grade not in limits:
        return "the grade is not in the list"
    if limits[grade] * 10 > total:
        return "the grade is better than the total allows"
    return None


# ---- changed inputs

def changes(data, rng):
    names = [*MAKERS, "bonus added", "minimum moved"]
    rng.shuffle(names)
    found = []
    for name in dict.fromkeys(names):
        if len(found) == CHANGES_PER_INPUT:
            break
        changed = MAKERS[name][0](copy.deepcopy(data), rng)
        if changed is not None:
            found.append((name, changed))
    return found


def compare(name, data, output, changed, changed_output):
    return MAKERS[name][1](data, output, changed, changed_output)


# 3, "Output", "Marks" and "Total and grade": the order of marks, students and categories, the names of the assignments, a
# shift of all dates and a common factor in the weights change nothing but the order and names in the output.
def _rearrange(data, rng):
    dates = [data["as_of"], *(a["due"] for a in data["assignments"]), *(m["submitted"] for m in data["marks"])]
    low = max(-400, (date(2000, 1, 1) - _day(min(dates))).days)
    high = min(400, (date(2099, 12, 31) - _day(max(dates))).days)
    days = rng.randint(low, high)
    data["as_of"] = _shift(data["as_of"], days)
    ids = [a["id"] for a in data["assignments"]]
    new = dict(zip(ids, rng.sample(ids, len(ids))))
    for assignment in data["assignments"]:
        assignment["id"], assignment["due"] = new[assignment["id"]], _shift(assignment["due"], days)
    for mark in data["marks"]:
        mark["assignment"], mark["submitted"] = new[mark["assignment"]], _shift(mark["submitted"], days)
    weights = [c["weight"] for c in data["categories"]]
    common, factor = gcd(*weights), rng.randint(1, 100 // max(weights))
    for category in data["categories"]:
        category["weight"] = category["weight"] * factor if factor > 1 else category["weight"] // common
    for key in ("marks", "students", "categories"):
        rng.shuffle(data[key])
    return data


def _rearranged(data, output, changed, changed_output):
    new = {a["id"]: b["id"] for a, b in zip(data["assignments"], changed["assignments"])}
    after = _rows(changed_output)
    for student, row in _rows(output).items():
        for line in row["lines"].values():
            line["dropped"] = [new[name] for name in line["dropped"]]
        if row != after[student]:
            return f"{student}: the answer depends on order, names, the calendar or the scale of the weights"
    return None


# 3, "Marks": what an excused entry says has no effect; missing work due before `as_of` counts as a mark of 0 points; missing
# work due on `as_of` or later is left out like excused work; the day of work that is not late has no effect; an added
# assignment that is left out for every student has no effect.
def _restate(data, rng):
    entries = _entries(data)
    for assignment in data["assignments"]:
        due = assignment["due"]
        for student in data["students"]:
            mark = entries.get((student, assignment["id"]))
            if mark is None:
                if rng.random() < 0.6:
                    late = due < data["as_of"]
                    data["marks"].append(_entry(student, assignment, 0 if late else assignment["max"], data["as_of"], not late))
            elif mark["excused"]:
                mark["points"] = rng.randint(0, assignment["max"])
                mark["submitted"] = data["as_of"]
            elif mark["submitted"] <= due:
                mark["submitted"] = min(due, data["as_of"]) if rng.random() < 0.6 else max("2000-01-01", _earlier(mark["submitted"], 3))
    if len(data["assignments"]) < 40:
        category = rng.choice(data["categories"])["name"]
        added = {"id": _fresh(data["assignments"], "id"), "category": category, "max": rng.randint(50, 100),
                 "due": data["as_of"], "bonus": rng.random() < 0.15}
        if rng.random() < 0.5:
            added["due"] = _earlier(data["as_of"], 5)
            data["marks"] += [_entry(s, added, rng.randint(0, added["max"]), added["due"], True) for s in data["students"]]
        data["assignments"].insert(rng.randint(0, len(data["assignments"])), added)
    return data


# 3, "Marks": `late_percent` percent of `max` is deducted for each day, but at most half of the points. So a late mark and a
# mark in time that has the points left after the deduction are worth the same.
def _trade_lateness(data, rng):
    tops = {a["id"]: a for a in data["assignments"]}
    traded = False
    for mark in data["marks"]:
        assignment, points = tops[mark["assignment"]], mark["points"]
        if mark["excused"] or not points or rng.random() < 0.2:
            continue
        rate = data["late_percent"] * assignment["max"]  # hundredths of a point for each day
        days = (_day(mark["submitted"]) - _day(assignment["due"])).days
        if days > 0:
            if 2 * days * rate >= 100 * points:
                if points % 2:
                    continue
                mark["points"] = points // 2
            elif days * rate % 100:
                continue
            else:
                mark["points"] = points - days * rate // 100
            mark["submitted"] = assignment["due"]
        else:
            room = (_day(data["as_of"]) - _day(assignment["due"])).days
            if room < 1:
                continue
            days = rng.randint(1, min(room, 12))
            taken = days * rate
            if taken % 100 == 0 and taken // 100 <= points and points + taken // 100 <= assignment["max"]:
                mark["points"] = points + taken // 100
            elif taken >= 100 * points and 2 * points <= assignment["max"]:
                mark["points"] = 2 * points
            else:
                continue
            mark["submitted"] = _shift(assignment["due"], days)
        traded = True
    return data if traded else None


def _unchanged(data, output, changed, changed_output):
    after = _rows(changed_output)
    for student, row in _rows(output).items():
        if row != after[student]:
            return f"{student}: the answer changed, though the marks count the same"
    return None


# 3, "Category results" and "Total and grade": a category without regular marks has no result, even with bonus marks, and
# neither counts in the total nor lowers the grade.
def _add_category(data, rng):
    if len(data["categories"]) > 5:
        return None
    name = _fresh(data["categories"], "name")
    data["categories"].insert(rng.randint(0, len(data["categories"])),
                              {"name": name, "weight": rng.randint(50, 100), "drop": rng.randint(0, 2), "minimum": 100})
    if len(data["assignments"]) < 40 and rng.random() < 0.6:
        added = {"id": _fresh(data["assignments"], "id"), "category": name, "max": 10, "due": data["as_of"], "bonus": True}
        data["assignments"].insert(rng.randint(0, len(data["assignments"])), added)
        data["marks"] += [_entry(s, added, rng.randint(5, 10), data["as_of"], False) for s in data["students"]]
    return data


def _category_added(data, output, changed, changed_output):
    known = {c["name"] for c in data["categories"]}
    name = next(c["name"] for c in changed["categories"] if c["name"] not in known)
    after = _rows(changed_output)
    for student, row in _rows(output).items():
        if after[student]["lines"].pop(name) != {"result": None, "dropped": []} or row != after[student]:
            return f"{student}: a category without regular marks has an effect"
    return None


# 3, "Marks", "Category results" and "Total and grade": with all points, `late_percent`, every `minimum` and every `from`
# divided by one number, results and total are divided by it too (unless the limit of 100 percent applies), and the
# dropped marks and the grade stay.
def _divide(data, rng):
    common = gcd(data["late_percent"], *(m["points"] for m in data["marks"]), *(c["minimum"] for c in data["categories"]),
                 *(g["from"] for g in data["grades"]))
    if common < 2:
        return None
    factor = max(k for k in range(1, 11) if common % k == 0)
    if factor < 2:
        return None
    data["late_percent"] //= factor
    for key, field in (("marks", "points"), ("categories", "minimum"), ("grades", "from")):
        for item in data[key]:
            item[field] //= factor
    return data


def _divided(data, output, changed, changed_output):
    after = _rows(changed_output)
    factor = next(Fraction(old, new) for old, new in _scaled_pairs(data, changed) if new)
    for student, row in _rows(output).items():
        other = after[student]
        limited = False
        for name, line in row["lines"].items():
            if line["dropped"] != other["lines"][name]["dropped"]:
                return f"{student}: other marks are dropped after dividing all points"
            old, new = line["result"], other["lines"][name]["result"]
            limited |= old == 1000
            if old != 1000 and not _is_multiple(old, new, factor):
                return f"{student}: the result does not follow the points"
        if not limited and not _is_multiple(row["total"], other["total"], factor):
            return f"{student}: the total does not follow the points"
        if not limited and row["grade"] != other["grade"]:
            return f"{student}: the grade changes, though total and limits are divided alike"
    return None


def _scaled_pairs(data, changed):
    yield data["late_percent"], changed["late_percent"]
    for key, field in (("marks", "points"), ("categories", "minimum"), ("grades", "from")):
        yield from ((a[field], b[field]) for a, b in zip(data[key], changed[key]))


def _is_multiple(old, new, factor):
    if old is None or new is None:
        return old is new
    return abs(new * factor - old) < (factor + 1) / 2


# 3, "Category results", "Total and grade" and "Output": with every regular mark in time turned from p into `max` - p points,
# a result without bonus, late or dropped marks turns from r into 100 percent - r, and so does the total. Both are rounded
# half up, so they add up to 1000 or, for exact halves, 1001. With the limits turned too, a total can't miss both a
# `from` and its counterpart, as "not above the total" includes an equal one.
def _mirror(data, rng):
    entries = _entries(data)
    if not any(_mirrors(data, entries, s, c) for s in data["students"] for c in data["categories"]):
        return None
    for assignment in data["assignments"]:
        if assignment["bonus"]:
            continue
        for student in data["students"]:
            mark = entries.get((student, assignment["id"]))
            if mark is None:
                if assignment["due"] < data["as_of"]:
                    data["marks"].append(_entry(student, assignment, assignment["max"], assignment["due"], False))
            elif not mark["excused"] and (mark["submitted"] <= assignment["due"] or not mark["points"]):
                mark["points"] = assignment["max"] - mark["points"]
                mark["submitted"] = min(mark["submitted"], assignment["due"])
    limits = sorted({100 - g["from"] for g in data["grades"]} | {0}, reverse=True)
    limits = limits[len(limits) - 10:] if len(limits) > 10 else limits
    data["grades"] = [{"grade": f"m{i}", "from": limit} for i, limit in enumerate(limits)]
    for category in data["categories"]:
        category["minimum"] = 0
    return data


def _mirrors(data, entries, student, category):
    """Whether the student has no bonus, late or dropped marks in the category."""
    if category["drop"] and len(_counted(data, entries, student, category["name"])) > 1:
        return False
    for assignment in data["assignments"]:
        mark = entries.get((student, assignment["id"]))
        if assignment["category"] == category["name"] and mark and not mark["excused"] and mark["points"]:
            if assignment["bonus"] or mark["submitted"] > assignment["due"]:
                return False
    return True


def _mirrored(data, output, changed, changed_output):
    entries, after = _entries(data), _rows(changed_output)
    for student, row in _rows(output).items():
        other, whole, lowered = after[student], True, False
        for category in data["categories"]:
            old, new = row["lines"][category["name"]]["result"], other["lines"][category["name"]]["result"]
            if (old is None) != (new is None):
                return f"{student}: a result comes or goes with the points"
            if old is None:
                continue
            lowered |= _below(old, category["minimum"]) is not False
            if not _mirrors(data, entries, student, category):
                whole = False
            elif old + new not in (1000, 1001):
                return f"{student}: the result and its counterpart don't add up"
        if not whole or row["total"] is None:
            continue
        if row["total"] + other["total"] not in (1000, 1001):
            return f"{student}: the total and its counterpart don't add up"
        if lowered:
            continue
        i, j = _place(data, row["grade"]), _place(changed, other["grade"])
        if i and j and data["grades"][i - 1]["from"] + changed["grades"][j - 1]["from"] <= 100:
            return f"{student}: the total misses a limit and its counterpart"
    return None


# 3, "Category results", "Dropped marks" and "Total and grade": added bonus points raise the result by those points over the
# sum of the regular `max` kept, up to 100 percent, and the total by the category's part of that. The dropped marks stay.
def _add_bonus(data, rng):
    names = [c["name"] for c in data["categories"] if any(a["category"] == c["name"] and not a["bonus"] for a in data["assignments"])]
    if not names or len(data["assignments"]) > 39:
        return None
    sums = {name: sum(a["max"] for a in data["assignments"] if a["category"] == name and not a["bonus"]) for name in names}
    points, name = rng.randint(1, 40), rng.choice(names)
    even = [key for key in names if sums[key] % 16 == 0 and sums[key] <= 800]
    if even and rng.random() < 0.75:
        name = rng.choice(even)
        points = sums[name] // 8 // gcd(sums[name] // 8, 125)  # raises the result by an odd number of tenths
    added = {"id": _fresh(data["assignments"], "id"), "category": name, "max": rng.randint(max(points, 30), 100),
             "due": data["as_of"], "bonus": True}
    data["assignments"].insert(rng.randint(0, len(data["assignments"])), added)
    data["marks"] += [_entry(s, added, points, data["as_of"], False) for s in data["students"]]
    return data


def _bonus_added(data, output, changed, changed_output):
    added = _added(data, changed)
    points = next(m["points"] for m in changed["marks"] if m["assignment"] == added["id"])
    weights = {c["name"]: c["weight"] for c in data["categories"]}
    tops = {a["id"]: a["max"] for a in data["assignments"]}
    entries, after, name = _entries(data), _rows(changed_output), added["category"]
    for student, row in _rows(output).items():
        other = after[student]
        if [x["dropped"] for x in row["lines"].values()] != [x["dropped"] for x in other["lines"].values()]:
            return f"{student}: a bonus mark changes which marks are dropped"
        if any(line != other["lines"][key] for key, line in row["lines"].items() if key != name):
            return f"{student}: a bonus mark changes another category"
        old, new = row["lines"][name]["result"], other["lines"][name]["result"]
        if old is None:
            if row != other:
                return f"{student}: a bonus mark alone has an effect"
            continue
        kept = _counted(data, entries, student, name) - set(row["lines"][name]["dropped"])
        rise = Fraction(1000 * points, sum(tops[key] for key in kept))
        part = Fraction(weights[name], sum(weights[key] for key, line in row["lines"].items() if line["result"] is not None))
        gain = other["total"] - row["total"]
        if new < 1000:
            if not _rises(new - old, rise) or not _rises(gain, rise * part):
                return f"{student}: result or total does not rise by the bonus points"
        elif old + rise < 999 or gain < 0 or abs(gain - (1000 - old) * part) > 1 + part:
            return f"{student}: result or total does not rise up to the limit"
        if _place(changed, other["grade"]) > _place(data, row["grade"]):
            return f"{student}: a bonus mark makes the grade worse"
    return None


def _rises(difference, rise):
    """Whether two numbers rounded half up can differ by this, if the exact ones differ by `rise`."""
    return difference == rise if rise.denominator == 1 else abs(difference - rise) < 1


# 3, "Dropped marks": with `drop` one higher, one more mark is dropped, unless only one is kept. The marks dropped before
# stay dropped, and as the lowest mark goes, neither result nor total nor grade gets worse.
def _raise_drop(data, rng):
    used = {a["category"] for a in data["assignments"] if not a["bonus"]}
    fitting = [c for c in data["categories"] if c["drop"] < 10 and c["name"] in used]
    if not fitting:
        return None
    rng.choice(fitting)["drop"] += 1
    return data


def _drop_raised(data, output, changed, changed_output):
    name = next(a["name"] for a, b in zip(data["categories"], changed["categories"]) if a != b)
    entries, after = _entries(data), _rows(changed_output)
    for student, row in _rows(output).items():
        other = after[student]
        if any(line != other["lines"][key] for key, line in row["lines"].items() if key != name):
            return f"{student}: `drop` changes another category"
        old, new = row["lines"][name], other["lines"][name]
        kept = len(_counted(data, entries, student, name)) - len(old["dropped"])
        if not set(old["dropped"]) <= set(new["dropped"]) or len(new["dropped"]) - len(old["dropped"]) != (kept > 1):
            return f"{student}: a higher `drop` does not drop one more mark"
        if old["result"] is None or kept < 2:
            if row != other:
                return f"{student}: a higher `drop` has an effect without a mark to drop"
        elif new["result"] < old["result"] or other["total"] < row["total"] or _place(changed, other["grade"]) > _place(data, row["grade"]):
            return f"{student}: dropping the lowest mark makes the result worse"
    return None


# 3, "Dropped marks": an assignment with `max` and all its points multiplied by one number keeps its shares. Between equal
# shares the higher `max` is dropped first, so a dropped mark stays dropped if it grows, and a kept one stays if it shrinks.
def _resize(data, rng):
    drops = {c["name"]: c["drop"] for c in data["categories"]}
    fitting = [a for a in data["assignments"] if not a["bonus"] and drops[a["category"]]]
    rng.shuffle(fitting)
    for assignment in fitting:
        marks = [m for m in data["marks"] if m["assignment"] == assignment["id"]]
        factors = _factors(assignment, marks)
        if factors:
            factor = rng.choice(factors)
            for item, field in [(assignment, "max"), *((m, "points") for m in marks)]:
                item[field] = int(item[field] * factor)
            return data
    return None


def _factors(assignment, marks):
    """The factors other than 1 that keep `max` and all points whole and allowed."""
    common = gcd(assignment["max"], *(m["points"] for m in marks))
    found = [Fraction(k) for k in (2, 3, 4, 5, 8) if assignment["max"] * k <= 100]
    return found + [Fraction(1, k) for k in (2, 3, 4, 5, 8, 10) if common % k == 0]


def _resized(data, output, changed, changed_output):
    old, new = next((a, b) for a, b in zip(data["assignments"], changed["assignments"]) if a != b)
    name, category, after = old["id"], old["category"], _rows(changed_output)
    for student, row in _rows(output).items():
        lines, others = row["lines"], after[student]["lines"]
        if any(line != others[key] for key, line in lines.items() if key != category):
            return f"{student}: an assignment changes another category"
        before, now = set(lines[category]["dropped"]), set(others[category]["dropped"])
        if len(before) != len(now):
            return f"{student}: the number of dropped marks changes with the size of an assignment"
        if (name in before) == (new["max"] > old["max"]):
            if before != now:
                return f"{student}: other marks are dropped, though the shares are the same"
            if name in before and row != after[student]:
                return f"{student}: the size of a dropped mark has an effect"
        elif before - now - {name} and now - before - {name}:
            return f"{student}: marks of other assignments change places"
    return None


# 3, "Dropped marks": of an assignment and an added copy with equal shares, the one with the higher `max` is dropped first,
# and with equal `max` the one that comes first. The copy can take the place of a dropped mark, but no other can.
def _add_twin(data, rng):
    drops = {c["name"]: c["drop"] for c in data["categories"]}
    fitting = [a for a in data["assignments"] if not a["bonus"] and drops[a["category"]]]
    if not fitting or len(data["assignments"]) > 39:
        return None
    assignment = rng.choice(fitting)
    marks = [m for m in data["marks"] if m["assignment"] == assignment["id"]]
    factors = _factors(assignment, marks)
    factor = rng.choice(factors) if factors and rng.random() < 0.5 else 1
    twin = {**assignment, "id": _fresh(data["assignments"], "id"), "max": int(assignment["max"] * factor)}
    data["assignments"].insert(rng.randint(0, len(data["assignments"])), twin)
    data["marks"] += [{**m, "assignment": twin["id"], "points": int(m["points"] * factor)} for m in marks]
    return data


def _twin_added(data, output, changed, changed_output):
    twin = _added(data, changed)
    # the original is the one whose entries were copied, found by its shares
    original = _original(data, changed, twin)
    category = twin["category"]
    order = [a["id"] for a in changed["assignments"]]
    pair = sorted((original, twin), key=lambda a: (-a["max"], order.index(a["id"])))
    first, second = (a["id"] for a in pair)
    drop = next(c["drop"] for c in data["categories"] if c["name"] == category)
    entries, after = _entries(data), _rows(changed_output)
    for student, row in _rows(output).items():
        other = after[student]
        if original["id"] not in _counted(data, entries, student, category):
            if row != other:
                return f"{student}: a copy of an assignment that is left out has an effect"
            continue
        if any(line != other["lines"][key] for key, line in row["lines"].items() if key != category):
            return f"{student}: an added assignment changes another category"
        before, now = set(row["lines"][category]["dropped"]), set(other["lines"][category]["dropped"])
        if second in now and first not in now:
            return f"{student}: of two marks with equal shares the wrong one is dropped"
        if len(before) == drop and (len(now) != drop or not now - {twin["id"]} <= before):
            return f"{student}: an added mark makes another one dropped"
    return None


def _original(data, changed, twin):
    def shares(assignment):
        return {m["student"]: (Fraction(m["points"], assignment["max"]), m["submitted"], m["excused"])
                for m in changed["marks"] if m["assignment"] == assignment["id"]}

    wanted = shares(twin)
    return next(a for a in data["assignments"] if not a["bonus"] and a["category"] == twin["category"]
                and a["due"] == twin["due"] and shares(a) == wanted)


# 3, "Total and grade": each category whose result is below its `minimum` lowers the grade by one step, never beyond the last
# grade. So a new `minimum` for one category moves the grade by one step or not at all, and changes nothing else.
def _move_minimum(data, rng):
    used = {a["category"] for a in data["assignments"] if not a["bonus"]}
    fitting = [c for c in data["categories"] if c["name"] in used] or data["categories"]
    category = rng.choice(fitting)
    category["minimum"] = 0 if category["minimum"] else rng.choice((1, 50, 80, 100))
    return data


def _minimum_moved(data, output, changed, changed_output):
    old, new = next((a, b) for a, b in zip(data["categories"], changed["categories"]) if a != b)
    after, last = _rows(changed_output), len(data["grades"]) - 1
    for student, row in _rows(output).items():
        other = after[student]
        if row["lines"] != other["lines"] or row["total"] != other["total"]:
            return f"{student}: `minimum` changes a result, the total or the dropped marks"
        result = row["lines"][old["name"]]["result"]
        if result is None:
            if row["grade"] != other["grade"]:
                return f"{student}: a category without a result changes the grade"
            continue
        before, now = _below(result, old["minimum"]), _below(result, new["minimum"])
        places = _place(data, row["grade"]), _place(changed, other["grade"])
        if before is None or now is None:
            low, high = sorted(places)
            fits = high - low <= 1 and (places[0] >= places[1] if before is None else places[0] <= places[1])
        elif before == now:
            fits = places[0] == places[1]
        else:
            low, high = places if now else places[::-1]
            fits = high == min(low + 1, last)
        if not fits:
            return f"{student}: the grade does not follow the `minimum`"
    return None


# ---- small helpers

def _day(text):
    return date.fromisoformat(text)


def _shift(text, days):
    return (_day(text) + timedelta(days=days)).isoformat()


def _earlier(text, days):
    """The day `days` earlier, but not before the year 2000."""
    return max("2000-01-01", _shift(text, -days))


def _entry(student, assignment, points, submitted, excused):
    return {"student": student, "assignment": assignment["id"], "points": points, "submitted": submitted, "excused": excused}


def _fresh(items, field):
    taken = {item[field] for item in items}
    return next(f"new{n}" for n in range(len(items) + 1) if f"new{n}" not in taken)


def _added(data, changed):
    known = {a["id"] for a in data["assignments"]}
    return next(a for a in changed["assignments"] if a["id"] not in known)


def _entries(data):
    return {(m["student"], m["assignment"]): m for m in data["marks"]}


def _counted(data, entries, student, category):
    """The ids of the regular assignments of the category that are not left out for the student."""
    found = set()
    for assignment in data["assignments"]:
        if assignment["category"] == category and not assignment["bonus"]:
            mark = entries.get((student, assignment["id"]))
            if not mark["excused"] if mark else assignment["due"] < data["as_of"]:
                found.add(assignment["id"])
    return found


def _rows(output):
    return {row["student"]: {"total": row["total"], "grade": row["grade"],
                             "lines": {line["name"]: {"result": line["result"], "dropped": line["dropped"]} for line in row["categories"]}}
            for row in output}


def _place(data, grade):
    """The place of a grade in the list. A missing grade comes after all others."""
    return next((i for i, g in enumerate(data["grades"]) if g["grade"] == grade), len(data["grades"]))


def _below(result, minimum):
    """Whether a result in rounded tenths is below a whole percentage, or None if rounding hides it."""
    if minimum == 0 or result > 10 * minimum:
        return False
    return True if result < 10 * minimum else None


MAKERS = {
    "rearranged": (_rearrange, _rearranged),
    "marks restated": (_restate, _unchanged),
    "lateness traded": (_trade_lateness, _unchanged),
    "category without regular marks added": (_add_category, _category_added),
    "points divided": (_divide, _divided),
    "marks mirrored": (_mirror, _mirrored),
    "bonus added": (_add_bonus, _bonus_added),
    "drop raised": (_raise_drop, _drop_raised),
    "assignment resized": (_resize, _resized),
    "twin added": (_add_twin, _twin_added),
    "minimum moved": (_move_minimum, _minimum_moved),
}
