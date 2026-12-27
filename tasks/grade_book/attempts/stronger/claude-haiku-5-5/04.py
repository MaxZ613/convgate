from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is a Fraction representing percent; return nearest integer tenths, half up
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

    assign_index = {a["id"]: i for i, a in enumerate(assignments)}
    assign_by_id = {a["id"]: a for a in assignments}
    mark_map = {}
    for m in marks:
        mark_map[(m["student"], m["assignment"])] = m

    out = []
    for stu in students:
        cat_results = []  # (name, weight, minimum, result Fraction or None)
        cat_dropped = {}
        for cat in categories:
            cname = cat["name"]
            # collect entries for this category
            entries = []  # dict: id, points(Fraction), max, bonus
            for a in assignments:
                if a["category"] != cname:
                    continue
                aid = a["id"]
                mk = mark_map.get((stu, aid))
                if mk is not None:
                    if mk["excused"]:
                        continue
                    pts = Fraction(mk["points"])
                    sub = _d(mk["submitted"])
                    due = _d(a["due"])
                    if sub > due:
                        days = (sub - due).days
                        ded = Fraction(late_pct * days * a["max"], 100)
                        cap = Fraction(mk["points"], 2)
                        if ded > cap:
                            ded = cap
                        pts = pts - ded
                    entries.append({"id": aid, "pts": pts, "max": a["max"],
                                    "bonus": a["bonus"]})
                else:
                    due = _d(a["due"])
                    if due < as_of:
                        entries.append({"id": aid, "pts": Fraction(0),
                                        "max": a["max"], "bonus": a["bonus"]})
            regular = [e for e in entries if not e["bonus"]]
            dropped = []
            if regular:
                # number to drop: at most drop, keep at least one
                k = min(cat["drop"], len(regular) - 1)
                order = sorted(
                    regular,
                    key=lambda e: (e["pts"] / e["max"], -e["max"],
                                   assign_index[e["id"]]),
                )
                drop_set = set()
                for e in order[:k]:
                    drop_set.add(e["id"])
                dropped = [e["id"] for e in
                           sorted(order[:k], key=lambda e: assign_index[e["id"]])]
                kept = [e for e in entries if e["id"] not in drop_set]
            else:
                kept = entries
            cat_dropped[cname] = dropped
            kept_reg = [e for e in kept if not e["bonus"]]
            if not kept_reg:
                result = None
            else:
                num = sum((e["pts"] for e in kept), Fraction(0))
                den = sum((Fraction(e["max"]) for e in kept_reg), Fraction(0))
                r = num / den * 100
                if r > 100:
                    r = Fraction(100)
                result = r
            cat_results.append((cname, cat["weight"], cat["minimum"], result))

        # total
        wsum = Fraction(0)
        wtot = 0
        for _, w, _, r in cat_results:
            if r is not None:
                wsum += r * w
                wtot += w
        if wtot == 0:
            total = None
            grade = None
        else:
            total = wsum / wtot
            idx = None
            for i, g in enumerate(grades):
                if g["from"] <= total:
                    idx = i
                    break
            if idx is None:
                idx = len(grades) - 1
            for _, _, mn, r in cat_results:
                if r is not None and r < mn:
                    idx = min(idx + 1, len(grades) - 1)
            grade = grades[idx]["grade"]

        out_cats = []
        for cname, _, _, r in cat_results:
            out_cats.append({
                "name": cname,
                "result": None if r is None else _round_tenths(r),
                "dropped": cat_dropped[cname],
            })
        out.append({
            "student": stu,
            "total": None if total is None else _round_tenths(total),
            "grade": grade,
            "categories": out_cats,
        })
    return out
