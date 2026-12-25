"""What must hold for any right answer. The number before each property is its kind in the brief."""
from datetime import date, timedelta
from math import gcd

DAY = timedelta(days=1)


def _tenths(value):
    return type(value) is int and 0 <= value <= 1000


def _regular(data, name):
    return [a for a in data["assignments"] if a["category"] == name and not a["bonus"]]


def check(data, output):
    # 1, "one entry per student, in the order of students", "one entry for each category, in the order of the input": shape.
    if type(output) is not list or [row["student"] for row in output] != data["students"]:
        return "not one entry per student, in order"
    marks = {(mark["student"], mark["assignment"]): mark for mark in data["marks"]}
    places = {row["grade"]: place for place, row in enumerate(data["grades"])}
    for row in output:
        if set(row) != {"student", "total", "grade", "categories"}:
            return "an entry does not have the right keys"
        if [c["name"] for c in row["categories"]] != [c["name"] for c in data["categories"]]:
            return "not one entry per category, in order"
        results = []
        for category, got in zip(data["categories"], row["categories"]):
            if set(got) != {"name", "result", "dropped"}:
                return "a category does not have the right keys"
            result, dropped = got["result"], got["dropped"]
            # 1, "a result above 100 percent is set to 100 percent": bounds.
            if result is not None and not _tenths(result):
                return "a result is not a whole number from 0 to 1000"
            if result is not None:
                results.append(result)
            regular = _regular(data, category["name"])
            own = {a["id"]: marks.get((row["student"], a["id"])) for a in regular}
            # 1, "a category in which the student has no regular marks has no result".
            if not regular and result is not None:
                return "a category without regular assignments has a result"
            if result is None and (dropped or any(mark and not mark["excused"] for mark in own.values())):
                return "a category with a regular mark has no result"
            # 1, "ids of the dropped assignments, in the order of assignments", "bonus marks are never dropped", an excused
            # assignment is left out, at most `drop` and not all.
            if dropped != [name for name in own if name in dropped]:
                return "dropped is not a list of regular assignments of the category, in order"
            if any(own[name] and own[name]["excused"] for name in dropped):
                return "an excused assignment is dropped"
            if len(dropped) > category["drop"] or dropped and len(dropped) >= len(regular):
                return "too many marks are dropped"
            # 1, "the lowest marks are dropped": no mark is dropped while a lower one is kept. Only between works handed in on
            # time, whose points stand in the input.
            sure = [(own[a["id"]]["points"], a["max"], a["id"] in dropped) for a in regular
                    if own[a["id"]] and not own[a["id"]]["excused"] and own[a["id"]]["submitted"] <= a["due"]]
            if any(p * top2 > p2 * top for p, top, gone in sure if gone for p2, top2, gone2 in sure if not gone2):
                return "a mark is dropped although a lower one is kept"
        # 1, "if no category has a result, there is no total and no grade".
        total, grade = row["total"], row["grade"]
        if (total is None) != (not results) or (grade is None) != (not results):
            return "total and grade don't fit the results"
        if results:
            # 1, "the weighted average of the results": it lies between the lowest and the highest.
            if type(total) is not int or not min(results) <= total <= max(results):
                return "the total is not between the lowest and the highest result"
            # 1, "the best one whose from is not above the total", lowered or not: a bound, the grade is never better.
            if grade not in places or data["grades"][places[grade]]["from"] * 10 > total:
                return "the grade is better than the total allows"
    return None


def changes(data, rng):
    found = [("written differently", _rewritten(data, rng)), ("no minimum, one zero more", _zero_added(data, rng))]
    if any(_rises(data)):
        found.append(_bonus_added(data, rng))
    return found


def _rewritten(data, rng):
    as_of = date.fromisoformat(data["as_of"])
    marks = {(mark["student"], mark["assignment"]): mark for mark in data["marks"]}

    def some_day(last):
        return max(date(2000, 1, 1), last - rng.choice([0, 0, 1, 20]) * DAY).isoformat()

    assignments, new_marks = [], []
    drops = {category["name"]: category["drop"] for category in data["categories"]}
    room = 38 - len(data["assignments"])
    for assignment in data["assignments"]:
        due, top = date.fromisoformat(assignment["due"]), assignment["max"]
        late_left, rows = False, []
        for student in data["students"]:
            mark = marks.get((student, assignment["id"]))
            new = {"student": student, "assignment": assignment["id"], "points": 0, "submitted": some_day(as_of),
                   "excused": False}
            if mark is None:
                if due >= as_of:  # left out
                    new["points"], new["excused"] = rng.randint(0, top), True
                new = new if rng.random() < 0.8 else None
            elif mark["excused"]:
                new["points"], new["excused"] = rng.randint(0, top), True
                new = None if due >= as_of and rng.random() < 0.5 else new
            else:
                days = (date.fromisoformat(mark["submitted"]) - due).days
                # The deduction in hundredths of a point, at most half of the points.
                deduction = min(max(0, days) * data["late_percent"] * top, 50 * mark["points"])
                if deduction % 100 == 0:
                    new.update(points=mark["points"] - deduction // 100, submitted=some_day(min(due, as_of)))
                else:
                    new, late_left = dict(mark), True
            if new:
                rows.append(new)
        parts = [dict(assignment)]
        if assignment["bonus"] and not late_left:
            parts[0]["max"] = rng.choice([top, 100])
        halves = top % 2 == 0 and all(row["points"] % 2 == 0 for row in rows)
        if halves and room > 0 and (assignment["bonus"] or drops[assignment["category"]] == 0):
            room -= 1
            half = parts[0]["max"] // 2 if parts[0]["max"] % 2 == 0 else top // 2
            parts = [{**assignment, "max": half}, {**assignment, "max": half, "id": f"half{room}"}]
            for row in rows:
                row["points"] //= 2
            rows += [{**row, "assignment": f"half{room}"} for row in rows]
        assignments += parts
        new_marks += rows

    later = {"id": "later", "category": rng.choice(data["categories"])["name"], "max": 100, "due": data["as_of"], "bonus": False}
    assignments.insert(rng.randint(0, len(assignments)), later)
    times = rng.randint(1, min(9, 100 // max(category["weight"] for category in data["categories"])))
    categories = [{**category, "weight": category["weight"] * times} for category in data["categories"]]
    if len(categories) < 6:
        categories.append({"name": "more", "weight": 100, "drop": 0, "minimum": 100})
        assignments.append({"id": "onlybonus", "category": "more", "max": 10, "due": data["as_of"], "bonus": True})
        new_marks += [{"student": student, "assignment": "onlybonus", "points": 9, "submitted": some_day(as_of),
                       "excused": False} for student in data["students"]]
    rng.shuffle(new_marks)
    return {**data, "categories": categories, "assignments": assignments, "marks": new_marks}


def _zero_added(data, rng):
    categories, assignments, marks = [], list(data["assignments"]), list(data["marks"])
    before = (date.fromisoformat(data["as_of"]) - DAY).isoformat()
    for n, category in enumerate(data["categories"]):
        category = {**category, "minimum": 0}
        if category["drop"] < 10 and len(assignments) < 40 and _regular(data, category["name"]):
            category["drop"] += 1
            assignments.insert(0, {"id": f"zero{n}", "category": category["name"], "max": 100, "due": before, "bonus": False})
            for student in data["students"]:
                if rng.random() < 0.5:  # else it is missing, which is 0 points too
                    marks.append({"student": student, "assignment": f"zero{n}", "points": 0,
                                  "submitted": rng.choice([before, data["as_of"]]), "excused": False})
        categories.append(category)
    return {**data, "categories": categories, "assignments": assignments, "marks": marks}


def _rises(data):
    """For each category the fewest bonus points that raise its result by a whole number of tenths, and that number. None
    unless the sum of `max` is the same for everybody and in plain sight: no drop, all work due, nobody excused."""
    excused = {mark["assignment"] for mark in data["marks"] if mark["excused"]}
    found = []
    for category in data["categories"]:
        regular = _regular(data, category["name"])
        top = sum(a["max"] for a in regular)
        plain = regular and category["drop"] == 0 and all(a["due"] < data["as_of"] and a["id"] not in excused for a in regular)
        points = top // gcd(top, 1000) if plain else 0
        found.append((points, 1000 * points // top) if plain and points <= 100 else None)
    return found


def _bonus_added(data, rng):
    assignments, marks = list(data["assignments"]), list(data["marks"])
    for n, rise in enumerate(_rises(data)):
        if rise and len(assignments) < 40:
            assignments.insert(rng.randint(0, len(assignments)), {
                "id": f"bonus{n}", "category": data["categories"][n]["name"], "max": rng.choice([rise[0], 100]),
                "due": data["as_of"], "bonus": True})
            marks += [{"student": student, "assignment": f"bonus{n}", "points": rise[0], "submitted": data["as_of"],
                       "excused": False} for student in data["students"]]
    return "bonus added", {**data, "assignments": assignments, "marks": marks}


def compare(name, data, output, changed, changed_output):
    places = {row["grade"]: place for place, row in enumerate(data["grades"])}
    for row, new in zip(output, changed_output):
        if name == "written differently":
            reason = _compare_rewritten(data, row, new)
        elif name == "bonus added":
            reason = _compare_bonus(data, row, changed, new, places)
        else:
            reason = _compare_zero(data, row, changed, new, places)
        if reason:
            return reason
    return None


def _compare_rewritten(data, row, new):
    # 3. None of this has an effect: missing work due before as_of entered as 0 points, missing work due later entered as
    # excused, other points and dates for excused work, late work entered as on time with the points left after the
    # deduction, the day of work on time, another `max` of a bonus assignment ("not part of that sum"), an assignment
    # without drops split into two halves ("the sum of the points divided by the sum of max"), work due on as_of that
    # nobody has handed in, all weights multiplied, and a category with nothing but a bonus assignment.
    count = len(data["categories"])
    if row["categories"] != [{**c, "dropped": [d for d in c["dropped"] if not d.startswith("half")]}
                             for c in new["categories"][:count]]:
        return "the same marks, written differently, have other results or drops"
    if (row["total"], row["grade"]) != (new["total"], new["grade"]):
        return "the same marks, written differently, have another total or grade"
    if any(c["result"] is not None for c in new["categories"][count:]):
        return "a category with only a bonus mark has a result"
    return None


def _compare_bonus(data, row, changed, new, places):
    # 3, "the sum of the points of all marks, bonus marks included, divided by the sum of max over the regular marks" and "an
    # exact half is rounded up": bonus points worth a whole number of tenths raise the result by just that number, up to
    # 100 percent, however it was rounded. The total rises by the weighted share of that.
    there = {assignment["id"] for assignment in changed["assignments"]}
    share = weights = 0
    exact = True
    for n, (category, rise, one, two) in enumerate(zip(data["categories"], _rises(data), row["categories"], new["categories"])):
        if one["dropped"] != two["dropped"] or (one["result"] is None) != (two["result"] is None):
            return "a bonus mark changed what is dropped, or whether there is a result"
        if one["result"] is None:
            continue
        up = rise[1] if rise and f"bonus{n}" in there else 0
        if two["result"] != min(1000, one["result"] + up):
            return "bonus points did not raise the result by their share of the sum of max"
        exact = exact and (not up or one["result"] + up < 1000)
        share += category["weight"] * up
        weights += category["weight"]
    if not weights:
        return None
    more = new["total"] - row["total"]
    if exact and not share // weights <= more <= -(-share // weights):
        return "the total did not rise by the weighted share of the bonus points"
    if more < 0 or places[new["grade"]] > places[row["grade"]]:
        return "bonus points made the total or the grade worse"
    return None


def _compare_zero(data, row, changed, new, places):
    # 3, "the drop lowest marks are dropped", "between equal shares the one with the higher max first, then the one that comes
    # first": 0 points out of 100 at the head of the list are the first to be dropped, so with one drop more that mark goes
    # and nothing else changes. Not compared for students without a regular mark, for whom it is the only one.
    sure = True
    lowest = highest = 0
    drops = [(a["drop"], b["drop"]) for a, b in zip(data["categories"], changed["categories"])]
    for n, (category, one, two) in enumerate(zip(data["categories"], row["categories"], new["categories"])):
        added = drops[n][0] != drops[n][1]
        if one["result"] is None and added:
            sure = False
            continue
        if one["result"] != two["result"] or ([f"zero{n}"] if added else []) + one["dropped"] != two["dropped"]:
            return "a mark of 0 with one drop more has another effect than being dropped"
        if one["result"] is not None:
            lowest += one["result"] < category["minimum"] * 10
            highest += one["result"] <= category["minimum"] * 10  # it may have been rounded up to the minimum
    if not sure or row["total"] is None:
        return None
    if row["total"] != new["total"]:
        return "the total depends on a dropped mark or on the minimum"
    # 3, "for each category whose result is below its minimum, the grade is lowered by one step, but never beyond the last":
    # with every minimum at 0 that can't happen, so the grade was worse by one step per category below its old minimum.
    last = len(places) - 1
    plain, grade = places[new["grade"]], places[row["grade"]]
    if not min(last, plain + lowest) <= grade <= min(last, plain + highest):
        return "the grade is not one step lower for each category below its minimum"
    return None
