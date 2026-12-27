from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is a Fraction representing percent; return nearest integer tenths, half up
    v = x * 10
    n = v.numerator
    dn = v.denominator
    # floor(v + 1/2)
    return (2 * n + dn) // (2 * dn)


def solve(data):
    as_of = _d(data["as_of"])
    late_pct = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks = data["marks"]

    assign_index = {a["id"]: i for i, a in enumerate(assignments)}
    mark_map = {}
    for m in marks:
        mark_map[(m["student"], m["assignment"])] = m

    cat_by_name = {c["name"]: c for c in categories}
    cat_order = {c["name"]: i for i, c in enumerate(categories)}

    results = []
    for stu in students:
        # per category: list of entries (assign, points_fraction_after_late, max, bonus)
        cat_entries = {c["name"]: [] for c in categories}
        for a in assignments:
            due = _d(a["due"])
            key = (stu, a["id"])
            mk = mark_map.get(key)
            if mk is not None:
                if mk["excused"]:
                    continue
                pts = Fraction(mk["points"])
                submitted = _d(mk["submitted"])
                if submitted > due:
                    days = (submitted - due).days
                    ded = Fraction(late_pct * days * a["max"], 100)
                    cap = Fraction(mk["points"], 2)
                    if ded > cap:
                        ded = cap
                    pts = pts - ded
                    if pts < 0:
                        pts = Fraction(0)
            else:
                if due < as_of:
                    pts = Fraction(0)
                else:
                    continue
            cat_entries[a["category"]].append({
                "id": a["id"],
                "points": pts,
                "max": a["max"],
                "bonus": a["bonus"],
                "idx": assign_index[a["id"]],
            })

        cat_out = []
        cat_results = {}
        for c in categories:
            name = c["name"]
            entries = cat_entries[name]
            regular = [e for e in entries if not e["bonus"]]
            bonus = [e for e in entries if e["bonus"]]
            dropped = []
            if regular:
                k = min(c["drop"], len(regular) - 1)
                if k > 0:
                    # sort by share ascending; tie: higher max first; then earlier index first
                    ordered = sorted(
                        regular,
                        key=lambda e: (e["points"] / e["max"], -e["max"], e["idx"]),
                    )
                    drop_set = ordered[:k]
                    dropped = sorted(drop_set, key=lambda e: e["idx"])
                    drop_ids = set(e["id"] for e in drop_set)
                else:
                    drop_ids = set()
                kept_reg = [e for e in regular if e["id"] not in drop_ids]
                kept_all = kept_reg + bonus
                num = sum((e["points"] for e in kept_all), Fraction(0))
                den = sum((Fraction(e["max"]) for e in kept_reg), Fraction(0))
                res = num / den * 100
                if res > 100:
                    res = Fraction(100)
                cat_results[name] = res
                cat_out.append({
                    "name": name,
                    "result": _round_tenths(res),
                    "dropped": [e["id"] for e in dropped],
                })
            else:
                cat_results[name] = None
                cat_out.append({
                    "name": name,
                    "result": None,
                    "dropped": [e["id"] for e in dropped],
                })

        # total
        wsum = Fraction(0)
        wtot = Fraction(0)
        for c in categories:
            r = cat_results[c["name"]]
            if r is not None:
                wsum += Fraction(c["weight"]) * r
                wtot += c["weight"]
        if wtot == 0:
            total = None
            grade = None
        else:
            total_f = wsum / wtot
            total = _round_tenths(total_f)
            gi = None
            for i, g in enumerate(grades):
                if Fraction(g["from"]) <= total_f:
                    gi = i
                    break
            if gi is None:
                gi = len(grades) - 1
            for c in categories:
                r = cat_results[c["name"]]
                if r is not None and r < c["minimum"]:
                    gi = min(gi + 1, len(grades) - 1)
            grade = grades[gi]["grade"]

        results.append({
            "student": stu,
            "total": total,
            "grade": grade,
            "categories": cat_out,
        })
    return results
