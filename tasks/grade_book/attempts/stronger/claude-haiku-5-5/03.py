from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = map(int, s.split("-"))
    return date(y, m, d)


def _round_tenths(x):
    # x is a Fraction representing percent; return nearest integer tenths, half up
    t = x * 10
    n = t.numerator
    dn = t.denominator
    # floor(t + 1/2)
    return (2 * n + dn) // (2 * dn)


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
    mark_by_key = {}
    for m in marks:
        mark_by_key[(m["student"], m["assignment"])] = m

    cat_names = [c["name"] for c in categories]
    cat_info = {c["name"]: c for c in categories}

    results = []
    for stu in students:
        # Build per-category list of kept entries
        cat_entries = {c["name"]: [] for c in categories}
        for a in assignments:
            aid = a["id"]
            cname = a["category"]
            due = _d(a["due"])
            key = (stu, aid)
            if key in mark_by_key:
                m = mark_by_key[key]
                if m["excused"]:
                    continue
                submitted = _d(m["submitted"])
                pts = Fraction(m["points"])
                if submitted > due:
                    days = (submitted - due).days
                    deduction = Fraction(late_pct * days * a["max"], 100)
                    cap = Fraction(m["points"], 2)
                    if deduction > cap:
                        deduction = cap
                    pts = pts - deduction
            else:
                if due < as_of:
                    pts = Fraction(0)
                else:
                    continue
            cat_entries[cname].append({
                "id": aid,
                "pts": pts,
                "max": a["max"],
                "bonus": a["bonus"],
                "idx": assign_index[aid],
            })

        cat_out = []
        weighted_sum = Fraction(0)
        weight_total = 0
        cat_results = {}
        for c in categories:
            cname = c["name"]
            entries = cat_entries[cname]
            regular = [e for e in entries if not e["bonus"]]
            bonus = [e for e in entries if e["bonus"]]
            # Determine drops
            drop_n = c["drop"]
            if len(regular) <= drop_n:
                drop_n = max(len(regular) - 1, 0)
            # sort regular by share asc, then max desc, then index asc
            order = sorted(
                regular,
                key=lambda e: (e["pts"] / e["max"], -e["max"], e["idx"]),
            )
            dropped_entries = order[:drop_n]
            dropped_ids = set(e["id"] for e in dropped_entries)
            dropped_list = [e["id"] for e in sorted(dropped_entries, key=lambda e: e["idx"])]
            kept_regular = [e for e in regular if e["id"] not in dropped_ids]
            kept_bonus = bonus
            if not regular:
                result = None
            else:
                num = sum((e["pts"] for e in kept_regular + kept_bonus), Fraction(0))
                den = sum((Fraction(e["max"]) for e in kept_regular), Fraction(0))
                if den == 0:
                    result = None
                else:
                    r = num / den * 100
                    if r > 100:
                        r = Fraction(100)
                    result = r
            cat_results[cname] = result
            if result is not None:
                weighted_sum += result * c["weight"]
                weight_total += c["weight"]
            cat_out.append({
                "name": cname,
                "result": None if result is None else _round_tenths(result),
                "dropped": dropped_list,
            })

        if weight_total > 0:
            total = weighted_sum / weight_total
            total_out = _round_tenths(total)
            # best grade whose from <= total
            gi = None
            for i, g in enumerate(grades):
                if g["from"] <= total:
                    gi = i
                    break
            if gi is None:
                gi = len(grades) - 1
            for c in categories:
                r = cat_results[c["name"]]
                if r is not None and r < c["minimum"]:
                    gi = min(gi + 1, len(grades) - 1)
            grade_out = grades[gi]["grade"]
        else:
            total_out = None
            grade_out = None

        results.append({
            "student": stu,
            "total": total_out,
            "grade": grade_out,
            "categories": cat_out,
        })

    return results
