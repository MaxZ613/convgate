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

    # index assignments by id
    assign_by_id = {a["id"]: a for a in assignments}
    # assignments by category in order
    assigns_by_cat = {}
    for idx, a in enumerate(assignments):
        assigns_by_cat.setdefault(a["category"], []).append((idx, a))

    # marks lookup: (student, assignment) -> mark
    mark_lookup = {}
    for m in marks:
        mark_lookup[(m["student"], m["assignment"])] = m

    result_list = []

    for student in students:
        cat_results = []  # list of dicts with name, result (Fraction or None), dropped list

        cat_result_values = []  # (weight, result_fraction) for total calc
        cat_minimum_fail = []  # list of bool per category (only if has result)

        for cat in categories:
            cat_name = cat["name"]
            weight = cat["weight"]
            drop = cat["drop"]
            minimum = cat["minimum"]

            cat_assigns = assigns_by_cat.get(cat_name, [])

            regular_marks = []  # (idx, assignment, points_fraction, max)
            bonus_marks = []  # (idx, assignment, points_fraction)

            for idx, a in cat_assigns:
                aid = a["id"]
                amax = a["max"]
                due = parse_date(a["due"])
                is_bonus = a["bonus"]

                key = (student, aid)
                m = mark_lookup.get(key)

                if m is not None and m.get("excused"):
                    continue

                if m is None:
                    # missing work
                    if due < as_of:
                        # counts as 0 points
                        points = Fraction(0)
                    else:
                        # left out
                        continue
                else:
                    pts = m["points"]
                    submitted = parse_date(m["submitted"])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent, 100) * amax * days_late
                        max_deduction = Fraction(pts, 1) * Fraction(1, 2)
                        if deduction > max_deduction:
                            deduction = max_deduction
                        points = Fraction(pts) - deduction
                    else:
                        points = Fraction(pts)

                if is_bonus:
                    bonus_marks.append((idx, a, points))
                else:
                    regular_marks.append((idx, a, points, amax))

            # determine drops among regular_marks
            n_regular = len(regular_marks)
            actual_drop = drop
            if n_regular > 0:
                # at least one must be kept
                if actual_drop >= n_regular:
                    actual_drop = n_regular - 1
            else:
                actual_drop = 0

            # sort to find lowest marks
            # share = points / max ascending is "lowest"
            # tie-break: higher max dropped first, then earlier in assignments order
            def sort_key(entry):
                idx, a, points, amax = entry
                share = points / amax
                return (share, -amax, idx)

            sorted_marks = sorted(regular_marks, key=sort_key)

            dropped_ids = set()
            for i in range(actual_drop):
                idx, a, points, amax = sorted_marks[i]
                dropped_ids.add(a["id"])

            kept_regular = [rm for rm in regular_marks if rm[1]["id"] not in dropped_ids]

            # compute result
            if len(kept_regular) == 0:
                cat_result = None
            else:
                sum_points = sum(rm[2] for rm in kept_regular)
                sum_points += sum(bm[2] for bm in bonus_marks)
                sum_max = sum(rm[3] for rm in kept_regular)
                if sum_max == 0:
                    cat_result = None
                else:
                    res = sum_points / sum_max
                    if res > 1:
                        res = Fraction(1)
                    cat_result = res

            # dropped ids in order of assignments
            dropped_in_order = [a["id"] for idx, a in cat_assigns if a["id"] in dropped_ids]

            cat_results.append({
                "name": cat_name,
                "result_fraction": cat_result,
                "dropped": dropped_in_order,
                "weight": weight,
                "minimum": minimum,
            })

        # compute total
        total_num = Fraction(0)
        total_den = Fraction(0)
        for cr in cat_results:
            if cr["result_fraction"] is not None:
                total_num += cr["result_fraction"] * cr["weight"]
                total_den += cr["weight"]

        if total_den == 0:
            total = None
            grade = None
        else:
            total_fraction = total_num / total_den
            # round to tenths of percent
            total_tenths_frac = total_fraction * 1000
            # round half up
            total_tenths = int((total_tenths_frac + Fraction(1, 2)).__floor__())
            total = total_tenths

            # determine grade based on total_fraction (as percent, compare with from)
            # from is in percent (0-100), total_fraction is 0-1
            # find best grade whose from <= total percent
            total_percent_frac = total_fraction * 100

            grade_idx = None
            for i, g in enumerate(grades):
                if g["from"] <= total_percent_frac:
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1

            # lower grade by one step for each category below minimum (but only one step total, not per category)
            # "the grade is then lowered by one step" - once, if any category fails? Let's re-read.

            # Re-reading: "For each category whose result is below its minimum, the grade is then lowered by one step"
            # This suggests it could be lowered multiple times - once per failing category.
            num_fails = 0
            for cr in cat_results:
                if cr["result_fraction"] is not None:
                    if cr["result_fraction"] * 100 < cr["minimum"]:
                        num_fails += 1

            new_idx = grade_idx + num_fails
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1

            grade = grades[new_idx]["grade"]

        # build category output
        categories_out = []
        for cr in cat_results:
            if cr["result_fraction"] is None:
                result_out = None
            else:
                result_tenths_frac = cr["result_fraction"] * 1000
                result_tenths = int((result_tenths_frac + Fraction(1, 2)).__floor__())
                result_out = result_tenths

            categories_out.append({
                "name": cr["name"],
                "result": result_out,
                "dropped": cr["dropped"],
            })

        result_list.append({
            "student": student,
            "total": total,
            "grade": grade,
            "categories": categories_out,
        })

    return result_list
