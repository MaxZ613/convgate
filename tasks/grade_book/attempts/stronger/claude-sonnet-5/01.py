from fractions import Fraction
from datetime import date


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
    # order index for assignments
    assign_order = {a["id"]: i for i, a in enumerate(assignments)}

    # assignments per category, in order
    cat_assignments = {c["name"]: [] for c in categories}
    for a in assignments:
        cat_assignments[a["category"]].append(a)

    # marks index: (student, assignment) -> mark
    mark_index = {}
    for m in marks:
        mark_index[(m["student"], m["assignment"])] = m

    result = []

    for student in students:
        cat_results = []
        cat_result_values = {}  # name -> Fraction or None
        cat_dropped = {}  # name -> list of ids

        for cat in categories:
            cname = cat["name"]
            cat_assigns = cat_assignments[cname]

            regular_marks = []  # list of dict: id, points(after late), max, order
            bonus_marks = []  # list of dict: id, points, max

            for a in cat_assigns:
                aid = a["id"]
                amax = a["max"]
                is_bonus = a["bonus"]
                due = parse_date(a["due"])

                key = (student, aid)
                if key in mark_index:
                    m = mark_index[key]
                    if m["excused"]:
                        continue
                    points = Fraction(m["points"])
                    submitted = parse_date(m["submitted"])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent, 100) * amax * days_late
                        max_deduction = Fraction(points, 1) / 2
                        if deduction > max_deduction:
                            deduction = max_deduction
                        points = points - deduction
                else:
                    # missing
                    if due < as_of:
                        points = Fraction(0)
                    else:
                        continue

                entry = {"id": aid, "points": points, "max": amax, "order": assign_order[aid]}
                if is_bonus:
                    bonus_marks.append(entry)
                else:
                    regular_marks.append(entry)

            drop = cat["drop"]
            n_regular = len(regular_marks)

            dropped_ids = []

            if n_regular == 0:
                # no regular marks -> no result
                cat_result_values[cname] = None
                cat_dropped[cname] = []
                continue

            # determine how many to drop
            actual_drop = drop
            if n_regular - drop < 1:
                actual_drop = n_regular - 1

            if actual_drop > 0:
                # sort to find lowest marks
                # share = points/max, compare ascending share
                # tie: higher max first (to drop), then earlier order first (to drop)
                def sort_key(e):
                    share = e["points"] / e["max"]
                    return (share, -e["max"], e["order"])

                sorted_marks = sorted(regular_marks, key=sort_key)
                to_drop = sorted_marks[:actual_drop]
                drop_ids_set = set(id(e) for e in to_drop)
                dropped_ids = [e["id"] for e in to_drop]
                kept_regular = [e for e in regular_marks if id(e) not in drop_ids_set]
            else:
                kept_regular = regular_marks

            # order dropped ids by assignment order in input
            dropped_ids_sorted = sorted(dropped_ids, key=lambda i: assign_order[i])

            total_points = sum(e["points"] for e in kept_regular)
            total_max = sum(e["max"] for e in kept_regular)

            # add bonus
            for e in bonus_marks:
                total_points += e["points"]

            if total_max == 0:
                cat_result_values[cname] = None
                cat_dropped[cname] = []
                continue

            result_frac = total_points / total_max
            if result_frac > 1:
                result_frac = Fraction(1)

            cat_result_values[cname] = result_frac
            cat_dropped[cname] = dropped_ids_sorted

        # compute total
        weighted_sum = Fraction(0)
        weight_sum = 0
        any_result = False
        for cat in categories:
            cname = cat["name"]
            r = cat_result_values[cname]
            if r is not None:
                any_result = True
                weighted_sum += r * cat["weight"]
                weight_sum += cat["weight"]

        if any_result and weight_sum > 0:
            total_frac = weighted_sum / weight_sum
        else:
            total_frac = None

        # grade
        grade_name = None
        if total_frac is not None:
            total_percent = total_frac * 100
            # find best grade with from <= total_percent
            # grades from best to worst, each from decreasing
            chosen_idx = None
            for i, g in enumerate(grades):
                if g["from"] <= total_percent:
                    chosen_idx = i
                    break
            if chosen_idx is None:
                chosen_idx = len(grades) - 1

            # lower by one step for each category below minimum
            lower_count = 0
            for cat in categories:
                cname = cat["name"]
                r = cat_result_values[cname]
                if r is not None:
                    minimum = Fraction(cat["minimum"], 100)
                    if r < minimum:
                        lower_count += 1

            new_idx = chosen_idx + lower_count
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1

            grade_name = grades[new_idx]["grade"]

        # round function: tenths of percent, round half up
        def round_tenths(frac):
            # frac is a fraction representing a ratio (0 to 1), convert to tenths of percent
            val = frac * 1000
            # round half up
            floor_val = val.numerator // val.denominator
            remainder = val - floor_val
            if remainder * 2 >= 1:
                return floor_val + 1
            else:
                return floor_val

        total_out = None
        if total_frac is not None:
            total_out = round_tenths(total_frac)

        cat_entries = []
        for cat in categories:
            cname = cat["name"]
            r = cat_result_values[cname]
            r_out = None
            if r is not None:
                r_out = round_tenths(r)
            cat_entries.append({
                "name": cname,
                "result": r_out,
                "dropped": cat_dropped[cname]
            })

        result.append({
            "student": student,
            "total": total_out,
            "grade": grade_name,
            "categories": cat_entries
        })

    return result
