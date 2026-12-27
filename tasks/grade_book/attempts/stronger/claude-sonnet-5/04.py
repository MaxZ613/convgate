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

    cat_by_name = {c["name"]: c for c in categories}
    assigns_by_cat = {c["name"]: [] for c in categories}
    for a in assignments:
        assigns_by_cat[a["category"]].append(a)

    marks_by_student = {}
    for m in marks:
        marks_by_student.setdefault(m["student"], {})[m["assignment"]] = m

    result = []

    for student in students:
        smarks = marks_by_student.get(student, {})
        cat_results = []  # per category: (name, result_fraction_or_None, dropped_ids, weight, minimum)

        for cat in categories:
            cname = cat["name"]
            cassigns = assigns_by_cat[cname]
            drop = cat["drop"]

            regular_entries = []  # (share_fraction, max, points_fraction, assignment_id, order_index)
            bonus_entries = []  # (points_fraction,)

            for idx, a in enumerate(cassigns):
                aid = a["id"]
                amax = a["max"]
                due = parse_date(a["due"])
                is_bonus = a["bonus"]

                mk = smarks.get(aid)
                if mk is not None and mk.get("excused"):
                    continue

                if mk is None:
                    if due < as_of:
                        pts = Fraction(0)
                        submitted = None
                    else:
                        continue
                else:
                    pts = Fraction(mk["points"])
                    submitted = parse_date(mk["submitted"])

                if submitted is not None and submitted > due:
                    days_late = (submitted - due).days
                    deduction = Fraction(late_percent, 100) * amax * days_late
                    max_deduction = pts / 2
                    if deduction > max_deduction:
                        deduction = max_deduction
                    pts = pts - deduction

                if is_bonus:
                    bonus_entries.append(pts)
                else:
                    share = pts / amax if amax != 0 else Fraction(0)
                    regular_entries.append((share, amax, pts, aid, idx))

            # Determine how many to drop
            n_regular = len(regular_entries)
            actual_drop = drop
            if n_regular - drop < 1:
                actual_drop = max(0, n_regular - 1)

            # Sort to find which to drop: lowest share first, tie-break higher max first, then earlier order
            # We want to pick 'actual_drop' lowest marks
            def sort_key(e):
                share, amax, pts, aid, idx = e
                return (share, -amax, idx)

            sorted_entries = sorted(regular_entries, key=sort_key)
            dropped_set = sorted_entries[:actual_drop]
            dropped_ids_unordered = {e[3] for e in dropped_set}

            kept_regular = [e for e in regular_entries if e[3] not in dropped_ids_unordered]

            # dropped ids in order of assignments list
            dropped_ids = [a["id"] for a in cassigns if a["id"] in dropped_ids_unordered]

            if n_regular == 0:
                cat_result = None
            else:
                sum_points = sum(e[2] for e in kept_regular) + sum(bonus_entries)
                sum_max = sum(e[1] for e in kept_regular)
                if sum_max == 0:
                    cat_result = Fraction(0)
                else:
                    cat_result = sum_points / sum_max
                    if cat_result > 1:
                        cat_result = Fraction(1)

            cat_results.append({
                "name": cname,
                "result": cat_result,
                "dropped": dropped_ids,
                "weight": cat["weight"],
                "minimum": cat["minimum"],
            })

        # Total
        weighted_sum = Fraction(0)
        weight_total = 0
        any_result = False
        for cr in cat_results:
            if cr["result"] is not None:
                any_result = True
                weighted_sum += cr["result"] * cr["weight"]
                weight_total += cr["weight"]

        if any_result and weight_total > 0:
            total_fraction = weighted_sum / weight_total
        elif any_result and weight_total == 0:
            total_fraction = Fraction(0)
        else:
            total_fraction = None

        # Grade
        grade = None
        if total_fraction is not None:
            total_percent = total_fraction * 100
            # find best grade whose from <= total_percent
            best_idx = None
            for i, g in enumerate(grades):
                if g["from"] <= total_percent:
                    best_idx = i
                    break
            if best_idx is None:
                best_idx = len(grades) - 1

            # lower by one step for each category below minimum
            lower_count = 0
            for cr in cat_results:
                if cr["result"] is not None:
                    result_percent = cr["result"] * 100
                    if result_percent < cr["minimum"]:
                        lower_count += 1

            new_idx = best_idx + lower_count
            if new_idx > len(grades) - 1:
                new_idx = len(grades) - 1
            grade = grades[new_idx]["grade"]

        # Format output
        def round_tenths_percent(frac):
            # frac is a fraction representing a proportion (0 to 1+), convert to tenths of percent
            val = frac * 1000  # tenths of percent
            # round to nearest integer, half rounds up
            floor_val = val.numerator // val.denominator
            remainder = val - floor_val
            half = Fraction(1, 2)
            if remainder > half:
                return floor_val + 1
            elif remainder == half:
                return floor_val + 1
            else:
                return floor_val

        out_categories = []
        for cr in cat_results:
            if cr["result"] is not None:
                res_val = round_tenths_percent(cr["result"])
            else:
                res_val = None
            out_categories.append({
                "name": cr["name"],
                "result": res_val,
                "dropped": cr["dropped"],
            })

        if total_fraction is not None:
            total_val = round_tenths_percent(total_fraction)
        else:
            total_val = None

        result.append({
            "student": student,
            "total": total_val,
            "grade": grade,
            "categories": out_categories,
        })

    return result
