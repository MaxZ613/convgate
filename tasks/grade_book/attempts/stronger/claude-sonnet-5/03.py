from datetime import date
from fractions import Fraction


def parse_date(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def solve(data):
    as_of = parse_date(data["as_of"])
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks = data["marks"]

    assign_by_id = {a["id"]: a for a in assignments}
    assign_index = {a["id"]: i for i, a in enumerate(assignments)}

    cat_assignments = {c["name"]: [] for c in categories}
    for a in assignments:
        cat_assignments[a["category"]].append(a)

    marks_by_student = {}
    for m in marks:
        marks_by_student.setdefault(m["student"], {})[m["assignment"]] = m

    results = []

    for student in students:
        smarks = marks_by_student.get(student, {})

        cat_results = []  # per category: (name, result_fraction_or_none, dropped_ids)

        cat_result_values = {}  # name -> Fraction result (percent, possibly >100 clipped)

        for cat in categories:
            cname = cat["name"]
            drop = cat["drop"]
            cat_assigns = cat_assignments[cname]

            regular_marks = []  # list of dict: id, points(after late), max, index
            bonus_marks = []  # list of dict: points, 

            for a in cat_assigns:
                aid = a["id"]
                amax = a["max"]
                is_bonus = a["bonus"]
                due = parse_date(a["due"])

                entry = smarks.get(aid)

                if entry is not None and entry.get("excused"):
                    continue  # excused, left out

                if entry is None:
                    # missing work
                    if due < as_of:
                        points = Fraction(0)
                        submitted = None
                    else:
                        continue  # left out
                else:
                    points = Fraction(entry["points"])
                    submitted = parse_date(entry["submitted"])

                if entry is not None and submitted is not None and submitted > due:
                    days_late = (submitted - due).days
                    deduction = Fraction(late_percent, 100) * amax * days_late
                    max_deduction = points / 2
                    if deduction > max_deduction:
                        deduction = max_deduction
                    points = points - deduction

                if is_bonus:
                    bonus_marks.append({
                        "id": aid,
                        "points": points,
                    })
                else:
                    regular_marks.append({
                        "id": aid,
                        "points": points,
                        "max": amax,
                        "index": assign_index[aid],
                    })

            # determine drops
            n_regular = len(regular_marks)
            actual_drop = drop
            if n_regular - drop < 1:
                actual_drop = max(0, n_regular - 1)

            # sort to find lowest shares
            def sort_key(m):
                share = Fraction(m["points"], m["max"]) if m["max"] != 0 else Fraction(0)
                # lower share first; for ties, higher max first (dropped first means we want to pick higher max first)
                # we want ascending by share, then descending by max, then ascending by index
                return (share, -m["max"], m["index"])

            sorted_marks = sorted(regular_marks, key=sort_key)

            dropped_ids_set = set()
            dropped_ids_ordered_temp = []
            for i in range(actual_drop):
                dropped_ids_set.add(sorted_marks[i]["id"])

            kept_regular = [m for m in regular_marks if m["id"] not in dropped_ids_set]

            # dropped ids in order of assignments list
            dropped_ids = [a["id"] for a in cat_assigns if a["id"] in dropped_ids_set]

            if n_regular == 0:
                cat_results.append({
                    "name": cname,
                    "result": None,
                    "dropped": dropped_ids,
                })
                continue

            total_points = sum(m["points"] for m in kept_regular)
            total_points += sum(m["points"] for m in bonus_marks)
            total_max = sum(m["max"] for m in kept_regular)

            if total_max == 0:
                result_fraction = Fraction(0)
            else:
                result_fraction = Fraction(total_points, total_max) * 100

            if result_fraction > 100:
                result_fraction = Fraction(100)

            cat_results.append({
                "name": cname,
                "result": result_fraction,
                "dropped": dropped_ids,
            })
            cat_result_values[cname] = result_fraction

        # compute total
        total_weight = 0
        weighted_sum = Fraction(0)
        has_any = False
        for cat in categories:
            cname = cat["name"]
            if cname in cat_result_values:
                has_any = True
                w = cat["weight"]
                weighted_sum += cat_result_values[cname] * w
                total_weight += w

        if has_any and total_weight > 0:
            total_fraction = weighted_sum / total_weight
        elif has_any and total_weight == 0:
            # edge case: weights sum to zero but some category has result
            total_fraction = Fraction(0)
        else:
            total_fraction = None

        # determine grade
        grade_name = None
        if total_fraction is not None:
            # grades from best to worst, each with 'from'
            # find best grade whose from <= total
            best_idx = None
            for i, g in enumerate(grades):
                if g["from"] <= total_fraction:
                    best_idx = i
                    break
            if best_idx is None:
                best_idx = len(grades) - 1

            # lower by one step for each category below minimum
            lower_count = 0
            for cat in categories:
                cname = cat["name"]
                if cname in cat_result_values:
                    if cat_result_values[cname] < cat["minimum"]:
                        lower_count += 1

            new_idx = best_idx + lower_count
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1

            grade_name = grades[new_idx]["grade"]

        # round function: round to nearest, half up
        def round_tenths_percent(frac):
            # frac is in percent units (0-100), need tenths of percent => multiply by 10
            val = frac * 10
            # round half up
            floor_val = val.numerator // val.denominator
            remainder = val - floor_val
            if remainder * 2 >= 1:
                return floor_val + 1
            else:
                return floor_val

        out_categories = []
        for cr in cat_results:
            if cr["result"] is None:
                out_categories.append({
                    "name": cr["name"],
                    "result": None,
                    "dropped": cr["dropped"],
                })
            else:
                out_categories.append({
                    "name": cr["name"],
                    "result": round_tenths_percent(cr["result"]),
                    "dropped": cr["dropped"],
                })

        out_total = None if total_fraction is None else round_tenths_percent(total_fraction)

        results.append({
            "student": student,
            "total": out_total,
            "grade": grade_name,
            "categories": out_categories,
        })

    return results
