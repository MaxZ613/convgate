def solve(data):
    from datetime import date
    from fractions import Fraction

    as_of = date.fromisoformat(data["as_of"])
    late_percent = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks_in = data["marks"]

    # index assignments
    assign_by_id = {a["id"]: a for a in assignments}
    assign_idx = {a["id"]: i for i, a in enumerate(assignments)}

    # group assignments by category, preserving order
    cat_assignments = {c["name"]: [] for c in categories}
    for a in assignments:
        cat_assignments[a["category"]].append(a)

    # index marks by (student, assignment)
    mark_by_key = {}
    for m in marks_in:
        mark_by_key[(m["student"], m["assignment"])] = m

    results = []

    for student in students:
        cat_results = []
        cat_result_values = {}  # name -> Fraction or None
        cat_dropped = {}  # name -> list of ids

        for cat in categories:
            cname = cat["name"]
            drop = cat["drop"]
            cat_assigns = cat_assignments[cname]

            # build list of effective marks: (assignment, points_fraction, is_bonus)
            regular_marks = []  # list of dicts: id, points(Fraction), max, order_idx
            bonus_marks = []  # list of (id, points)

            for a in cat_assigns:
                aid = a["id"]
                is_bonus = a["bonus"]
                due = date.fromisoformat(a["due"])
                key = (student, aid)
                m = mark_by_key.get(key)

                if m is not None and m.get("excused"):
                    continue

                if m is None:
                    # missing work
                    if due < as_of:
                        points = Fraction(0)
                    else:
                        continue
                else:
                    pts = Fraction(m["points"])
                    submitted = date.fromisoformat(m["submitted"])
                    if submitted > due:
                        days_late = (submitted - due).days
                        deduction = Fraction(late_percent, 100) * a["max"] * days_late
                        max_deduction = pts / 2
                        if deduction > max_deduction:
                            deduction = max_deduction
                        points = pts - deduction
                    else:
                        points = pts

                if is_bonus:
                    bonus_marks.append((aid, points))
                else:
                    regular_marks.append({
                        "id": aid,
                        "points": points,
                        "max": a["max"],
                        "order": assign_idx[aid]
                    })

            # determine drops among regular_marks
            n_regular = len(regular_marks)
            actual_drop = drop
            if n_regular > 0:
                if actual_drop >= n_regular:
                    actual_drop = n_regular - 1
            else:
                actual_drop = 0

            # sort to find lowest marks
            # share = points/max, lower share dropped first
            # tie: higher max dropped first
            # tie: earlier in assignments dropped first
            def sort_key(rm):
                share = rm["points"] / rm["max"]
                return (share, -rm["max"], rm["order"])

            sorted_marks = sorted(regular_marks, key=sort_key)
            dropped_ids = set()
            for i in range(actual_drop):
                dropped_ids.add(sorted_marks[i]["id"])

            kept_regular = [rm for rm in regular_marks if rm["id"] not in dropped_ids]

            if len(kept_regular) == 0:
                cat_result_values[cname] = None
                dropped_list = [a["id"] for a in cat_assigns if a["id"] in dropped_ids]
                cat_dropped[cname] = dropped_list
            else:
                total_points = sum(rm["points"] for rm in kept_regular)
                total_points += sum(p for (_, p) in bonus_marks)
                total_max = sum(rm["max"] for rm in kept_regular)
                result_frac = total_points / total_max
                if result_frac > 1:
                    result_frac = Fraction(1)
                cat_result_values[cname] = result_frac
                dropped_list = [a["id"] for a in cat_assigns if a["id"] in dropped_ids]
                cat_dropped[cname] = dropped_list

        # compute total
        total_weight = Fraction(0)
        weighted_sum = Fraction(0)
        any_result = False
        for cat in categories:
            cname = cat["name"]
            rv = cat_result_values[cname]
            if rv is not None:
                any_result = True
                weighted_sum += rv * cat["weight"]
                total_weight += cat["weight"]

        if any_result and total_weight > 0:
            total_frac = weighted_sum / total_weight
        elif any_result and total_weight == 0:
            # shouldn't happen since weight >=1 per constraints, but just in case
            total_frac = None
            any_result = False
        else:
            total_frac = None

        def round_tenths_percent(frac):
            # frac is fraction of 1 (i.e., 0 to 1), convert to tenths of percent
            # value = frac * 1000
            val = frac * 1000
            # round half up
            num = val.numerator
            den = val.denominator
            # compute floor division with half-up rounding
            # val = num/den
            q, r = divmod(num, den)
            if 2 * r >= den:
                q += 1
            return q

        if total_frac is not None:
            total_out = round_tenths_percent(total_frac)
        else:
            total_out = None

        # determine grade
        grade_out = None
        if total_frac is not None:
            total_val_tenths = total_frac * 1000  # exact fraction, compare in same units as 'from'*10
            # from is in percent, so from*10 is in tenths of percent
            # find best grade with from*10 <= total_val_tenths (using exact fraction comparison, not rounded)
            grade_idx = None
            for i, g in enumerate(grades):
                threshold = Fraction(g["from"] * 10)
                if threshold <= total_val_tenths:
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1

            # lower by one step for each category below minimum
            lower_count = 0
            for cat in categories:
                cname = cat["name"]
                rv = cat_result_values[cname]
                if rv is not None:
                    min_frac = Fraction(cat["minimum"], 100)
                    if rv < min_frac:
                        lower_count += 1

            new_idx = grade_idx + lower_count
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1
            grade_out = grades[new_idx]["grade"]

        # build categories output
        cat_out = []
        for cat in categories:
            cname = cat["name"]
            rv = cat_result_values[cname]
            if rv is not None:
                r_out = round_tenths_percent(rv)
            else:
                r_out = None
            cat_out.append({
                "name": cname,
                "result": r_out,
                "dropped": cat_dropped[cname]
            })

        results.append({
            "student": student,
            "total": total_out,
            "grade": grade_out,
            "categories": cat_out
        })

    return results
