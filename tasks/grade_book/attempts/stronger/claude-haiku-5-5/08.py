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
    assign_by_id = {a["id"]: a for a in assignments}
    mark_map = {}
    for m in marks:
        mark_map[(m["student"], m["assignment"])] = m

    cat_index = {c["name"]: i for i, c in enumerate(categories)}

    out = []
    for stu in students:
        # build per-category lists of entries
        cat_entries = [[] for _ in categories]
        for a in assignments:
            aid = a["id"]
            cat = a["category"]
            ci = cat_index[cat]
            due = _d(a["due"])
            mk = mark_map.get((stu, aid))
            if mk is not None:
                if mk["excused"]:
                    continue
                pts = Fraction(mk["points"])
                sub = _d(mk["submitted"])
                if sub > due:
                    days = (sub - due).days
                    ded = Fraction(late_pct * days * a["max"], 100)
                    cap = pts / 2
                    # deduction never more than half of points given
                    if ded > cap:
                        ded = cap
                    pts = pts - ded
                entry_pts = pts
            else:
                if due < as_of:
                    entry_pts = Fraction(0)
                else:
                    continue
            cat_entries[ci].append({
                "id": aid,
                "pts": entry_pts,
                "max": a["max"],
                "bonus": a["bonus"],
                "idx": assign_index[aid],
            })

        cat_results = []
        total_w = 0
        total_sum = Fraction(0)
        for ci, c in enumerate(categories):
            entries = cat_entries[ci]
            regular = [e for e in entries if not e["bonus"]]
            # sort regular for dropping: lowest share first; ties: higher max first, then earlier assignment
            order = sorted(
                regular,
                key=lambda e: (e["pts"] / e["max"], -e["max"], e["idx"]),
            )
            n_reg = len(regular)
            ndrop = min(c["drop"], max(0, n_reg - 1))
            dropped_entries = order[:ndrop]
            dropped_ids = set(e["id"] for e in dropped_entries)
            dropped_list = [a["id"] for a in assignments if a["id"] in dropped_ids]

            kept_pts = Fraction(0)
            kept_max = 0
            has_reg_kept = False
            for e in entries:
                if e["id"] in dropped_ids:
                    continue
                kept_pts += e["pts"]
                if not e["bonus"]:
                    kept_max += e["max"]
                    has_reg_kept = True
            if has_reg_kept and kept_max > 0:
                result = kept_pts / kept_max * 100
                if result > 100:
                    result = Fraction(100)
                result_t = _round_tenths(result)
                result_exact = result
                cat_results.append({
                    "name": c["name"],
                    "result": result_t,
                    "dropped": dropped_list,
                    "exact": result_exact,
                    "minimum": c["minimum"],
                    "weight": c["weight"],
                })
                total_w += c["weight"]
                total_sum += result_exact * c["weight"]
            else:
                cat_results.append({
                    "name": c["name"],
                    "result": None,
                    "dropped": dropped_list,
                    "exact": None,
                    "minimum": c["minimum"],
                    "weight": c["weight"],
                })

        if total_w > 0:
            total = total_sum / total_w
            total_t = _round_tenths(total)
            # grade: best whose from <= total
            gi = None
            for i, g in enumerate(grades):
                if Fraction(g["from"]) <= total:
                    gi = i
                    break
            if gi is None:
                gi = len(grades) - 1
            for cr in cat_results:
                if cr["exact"] is not None and cr["exact"] < cr["minimum"]:
                    gi = min(gi + 1, len(grades) - 1)
            grade = grades[gi]["grade"]
        else:
            total_t = None
            grade = None

        cats_out = []
        for cr in cat_results:
            cats_out.append({
                "name": cr["name"],
                "result": cr["result"],
                "dropped": cr["dropped"],
            })
        out.append({
            "student": stu,
            "total": total_t,
            "grade": grade,
            "categories": cats_out,
        })
    return out
