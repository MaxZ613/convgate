from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is a Fraction representing percent; return tenths, half rounds up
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

    assign_by_id = {a["id"]: a for a in assignments}
    assign_index = {a["id"]: i for i, a in enumerate(assignments)}
    mark_map = {}
    for m in marks:
        mark_map[(m["student"], m["assignment"])] = m

    cat_by_name = {c["name"]: c for c in categories}

    results = []
    for stu in students:
        # build per-category lists of marks
        cat_marks = {c["name"]: [] for c in categories}
        for a in assignments:
            aid = a["id"]
            cname = a["category"]
            due = _d(a["due"])
            m = mark_map.get((stu, aid))
            if m is not None and m["excused"]:
                continue
            if m is None:
                if due < as_of:
                    pts = Fraction(0)
                    shares_max = a["max"]
                else:
                    continue
            else:
                pts = Fraction(m["points"])
                sub = _d(m["submitted"])
                if sub > due:
                    days = (sub - due).days
                    deduction = Fraction(late_pct * a["max"] * days, 100)
                    cap = pts / 2
                    # deduction is never more than half the points given
                    if deduction > cap:
                        deduction = cap
                    pts = pts - deduction
            cat_marks[cname].append({
                "id": aid,
                "points": pts,
                "max": a["max"],
                "bonus": a["bonus"],
                "idx": assign_index[aid],
            })

        cat_results = []
        cat_result_vals = {}
        for c in categories:
            cname = c["name"]
            ms = cat_marks[cname]
            regular = [x for x in ms if not x["bonus"]]
            # determine dropped
            drop_n = c["drop"]
            dropped_ids = []
            kept_ids = set(x["id"] for x in ms)
            if regular:
                can_drop = min(drop_n, len(regular) - 1)
                if can_drop > 0:
                    ordered = sorted(
                        regular,
                        key=lambda x: (x["points"] / x["max"], -x["max"], x["idx"]),
                    )
                    for x in ordered[:can_drop]:
                        dropped_ids.append(x["id"])
                        kept_ids.discard(x["id"])
            kept = [x for x in ms if x["id"] in kept_ids]
            kept_reg = [x for x in kept if not x["bonus"]]
            if not kept_reg:
                result = None
            else:
                num = sum((x["points"] for x in kept), Fraction(0))
                den = sum((Fraction(x["max"]) for x in kept_reg), Fraction(0))
                r = num / den * 100
                if r > 100:
                    r = Fraction(100)
                result = r
            dropped_sorted = sorted(dropped_ids, key=lambda i: assign_index[i])
            cat_results.append({
                "name": cname,
                "result": result,
                "dropped": dropped_sorted,
            })
            cat_result_vals[cname] = result

        # total
        wsum = Fraction(0)
        wtot = Fraction(0)
        for c in categories:
            r = cat_result_vals[c["name"]]
            if r is not None:
                wsum += Fraction(c["weight"]) * r
                wtot += c["weight"]
        if wtot == 0:
            total = None
            grade = None
        else:
            total = wsum / wtot
            idx = None
            for gi, g in enumerate(grades):
                if g["from"] <= total:
                    idx = gi
                    break
            if idx is None:
                idx = len(grades) - 1
            for c in categories:
                r = cat_result_vals[c["name"]]
                if r is not None and r < c["minimum"]:
                    idx = min(idx + 1, len(grades) - 1)
            grade = grades[idx]["grade"]

        out_cats = []
        for cr in cat_results:
            out_cats.append({
                "name": cr["name"],
                "result": None if cr["result"] is None else _round_tenths(cr["result"]),
                "dropped": cr["dropped"],
            })
        results.append({
            "student": stu,
            "total": None if total is None else _round_tenths(total),
            "grade": grade,
            "categories": out_cats,
        })
    return results
