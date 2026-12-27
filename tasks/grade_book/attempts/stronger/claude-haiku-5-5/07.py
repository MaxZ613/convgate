from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is a Fraction representing percent; return nearest integer of x*10, half up
    v = x * 10
    n = v.numerator
    d = v.denominator
    # floor(v + 1/2)
    return (2 * n + d) // (2 * d)


def solve(data):
    as_of = _d(data["as_of"])
    late_pct = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks = data["marks"]

    assign_by_id = {a["id"]: a for a in assignments}
    assign_index = {a["id"]: i for i, a in enumerate(assignments)}
    mark_map = {}
    for m in marks:
        mark_map[(m["student"], m["assignment"])] = m

    cat_names = [c["name"] for c in categories]

    results = []
    for stu in students:
        # Build per-category list of kept/dropped marks
        cat_info = {}
        for c in categories:
            cname = c["name"]
            entries = []  # (assign_id, points(Fraction), max, bonus)
            for a in assignments:
                if a["category"] != cname:
                    continue
                aid = a["id"]
                due = _d(a["due"])
                mx = a["max"]
                m = mark_map.get((stu, aid))
                if m is not None:
                    if m["excused"]:
                        continue
                    pts = Fraction(m["points"])
                    sub = _d(m["submitted"])
                    if sub > due:
                        days = (sub - due).days
                        ded = Fraction(late_pct * mx * days, 100)
                        cap = Fraction(m["points"], 2)
                        if ded > cap:
                            ded = cap
                        pts = pts - ded
                    entries.append((aid, pts, mx, a["bonus"]))
                else:
                    if due < as_of:
                        entries.append((aid, Fraction(0), mx, a["bonus"]))
                    # else left out
            cat_info[cname] = entries

        cat_results = []
        total_num = Fraction(0)
        total_den = Fraction(0)
        cat_result_vals = {}
        for c in categories:
            cname = c["name"]
            entries = cat_info[cname]
            regular = [e for e in entries if not e[3]]
            drop_n = c["drop"]
            dropped_ids = set()
            if regular:
                keep_min = 1
                can_drop = max(0, len(regular) - keep_min)
                to_drop = min(drop_n, can_drop)
                if to_drop > 0:
                    ranked = sorted(
                        regular,
                        key=lambda e: (
                            Fraction(e[1], e[2]),
                            -e[2],
                            assign_index[e[0]],
                        ),
                    )
                    for e in ranked[:to_drop]:
                        dropped_ids.add(e[0])
            kept = [e for e in entries if e[0] not in dropped_ids]
            kept_regular = [e for e in kept if not e[3]]
            if not kept_regular:
                result = None
            else:
                pts_sum = sum((e[1] for e in kept), Fraction(0))
                max_sum = sum((Fraction(e[2]) for e in kept_regular), Fraction(0))
                r = pts_sum / max_sum * 100
                if r > 100:
                    r = Fraction(100)
                result = r
                cat_result_vals[cname] = result
                total_num += result * c["weight"]
                total_den += c["weight"]
            dropped_list = [a["id"] for a in assignments if a["id"] in dropped_ids and a["category"] == cname]
            cat_results.append({
                "name": cname,
                "result": None if result is None else _round_tenths(result),
                "dropped": dropped_list,
            })

        if total_den == 0:
            total_val = None
            grade_val = None
        else:
            total = total_num / total_den
            total_val = _round_tenths(total)
            grade_idx = None
            for i, g in enumerate(grades):
                if g["from"] <= total:
                    grade_idx = i
                    break
            if grade_idx is None:
                grade_idx = len(grades) - 1
            for c in categories:
                cname = c["name"]
                if cname in cat_result_vals and cat_result_vals[cname] < c["minimum"]:
                    grade_idx = min(grade_idx + 1, len(grades) - 1)
            grade_val = grades[grade_idx]["grade"]

        results.append({
            "student": stu,
            "total": total_val,
            "grade": grade_val,
            "categories": cat_results,
        })
    return results
