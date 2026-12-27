from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is Fraction representing percent; return tenths rounded half up
    v = x * 10
    # floor(v + 1/2)
    return int((v + Fraction(1, 2)).__floor__())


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
    mark_by_key = {(m["student"], m["assignment"]): m for m in marks}

    results = []
    for stu in students:
        cat_out = []
        cat_res = {}  # name -> Fraction or None
        for cat in categories:
            cname = cat["name"]
            # build list of marks for this student in this category
            entries = []  # dict with id, points(Fraction), max, bonus
            for a in assignments:
                if a["category"] != cname:
                    continue
                aid = a["id"]
                due = _d(a["due"])
                m = mark_by_key.get((stu, aid))
                if m is not None:
                    if m["excused"]:
                        continue
                    sub = _d(m["submitted"])
                    pts = Fraction(m["points"])
                    if sub > due:
                        days = (sub - due).days
                        ded = Fraction(late_pct * days * a["max"], 100)
                        cap = pts / 2
                        # deduction never more than half of points given
                        if ded > cap:
                            ded = cap
                        pts = pts - ded
                    entries.append({"id": aid, "pts": pts, "max": a["max"],
                                    "bonus": a["bonus"], "idx": assign_index[aid]})
                else:
                    if due < as_of:
                        entries.append({"id": aid, "pts": Fraction(0), "max": a["max"],
                                        "bonus": a["bonus"], "idx": assign_index[aid]})
                    # else left out

            regular = [e for e in entries if not e["bonus"]]
            dropped_ids = []
            drop_n = cat["drop"]
            if regular and drop_n > 0:
                ndrop = min(drop_n, len(regular) - 1)
                if ndrop > 0:
                    ordered = sorted(
                        regular,
                        key=lambda e: (e["pts"] / e["max"], -e["max"], e["idx"]),
                    )
                    to_drop = ordered[:ndrop]
                    dropped_set = set(e["id"] for e in to_drop)
                    dropped_ids = [a["id"] for a in assignments
                                   if a["id"] in dropped_set and a["category"] == cname]
                    entries = [e for e in entries if e["id"] not in dropped_set]

            regular_left = [e for e in entries if not e["bonus"]]
            if not regular_left:
                result = None
            else:
                num = sum((e["pts"] for e in entries), Fraction(0))
                den = sum((Fraction(e["max"]) for e in regular_left), Fraction(0))
                r = num / den * 100
                if r > 100:
                    r = Fraction(100)
                result = r
            cat_res[cname] = result
            cat_out.append({"name": cname,
                            "result": None if result is None else _round_tenths(result),
                            "dropped": dropped_ids,
                            "_raw": result})

        # total
        wsum = Fraction(0)
        wtot = 0
        for cat in categories:
            r = cat_res[cat["name"]]
            if r is not None:
                wsum += r * cat["weight"]
                wtot += cat["weight"]
        if wtot == 0:
            total = None
            grade = None
        else:
            total = wsum / wtot
            gi = None
            for i, g in enumerate(grades):
                if g["from"] <= total:
                    gi = i
                    break
            if gi is None:
                gi = len(grades) - 1
            for cat in categories:
                r = cat_res[cat["name"]]
                if r is not None and r < cat["minimum"]:
                    gi = min(gi + 1, len(grades) - 1)
            grade = grades[gi]["grade"]

        for c in cat_out:
            del c["_raw"]

        results.append({
            "student": stu,
            "total": None if total is None else _round_tenths(total),
            "grade": grade,
            "categories": cat_out,
        })
    return results
