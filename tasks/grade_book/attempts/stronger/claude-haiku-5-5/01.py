from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is a Fraction in percent units; return integer tenths, half up
    t = x * 10
    n = t.numerator
    d = t.denominator
    # floor(t + 1/2)
    return (2 * n + d) // (2 * d)


def solve(data):
    as_of = _d(data["as_of"])
    late_pct = data["late_percent"]
    categories = data["categories"]
    assignments = data["assignments"]
    grades = data["grades"]
    students = data["students"]
    marks_in = data["marks"]

    assign_index = {a["id"]: i for i, a in enumerate(assignments)}
    assign_by_id = {a["id"]: a for a in assignments}
    cat_by_name = {c["name"]: c for c in categories}

    mark_map = {}
    for m in marks_in:
        mark_map[(m["student"], m["assignment"])] = m

    out = []
    for stu in students:
        cat_results = []  # list of (cat, result Fraction or None, dropped list)
        for cat in categories:
            cname = cat["name"]
            cat_assigns = [a for a in assignments if a["category"] == cname]
            entries = []  # (assign, points Fraction, regular bool)
            for a in cat_assigns:
                key = (stu, a["id"])
                if key in mark_map:
                    m = mark_map[key]
                    if m["excused"]:
                        continue
                    due = _d(a["due"])
                    sub = _d(m["submitted"])
                    pts = Fraction(m["points"])
                    if sub > due:
                        days = (sub - due).days
                        ded = Fraction(late_pct * days * a["max"], 100)
                        cap = pts / 2
                        # deduction limited to half of points given
                        ded = min(ded, cap)
                        pts = pts - ded
                    entries.append((a, pts))
                else:
                    due = _d(a["due"])
                    if due < as_of:
                        entries.append((a, Fraction(0)))
                    # else left out
            regular = [(a, p) for (a, p) in entries if not a["bonus"]]
            bonus = [(a, p) for (a, p) in entries if a["bonus"]]

            drop_n = cat["drop"]
            dropped_ids = []
            dropped_set = set()
            if drop_n > 0 and regular:
                k = min(drop_n, len(regular) - 1)
                if k > 0:
                    ordered = sorted(
                        regular,
                        key=lambda ap: (
                            Fraction(ap[1]) / ap[0]["max"],
                            -ap[0]["max"],
                            assign_index[ap[0]["id"]],
                        ),
                    )
                    for a, _ in ordered[:k]:
                        dropped_set.add(a["id"])
                    dropped_ids = [a["id"] for a in assignments
                                   if a["id"] in dropped_set and a["category"] == cname]

            kept_reg = [(a, p) for (a, p) in regular if a["id"] not in dropped_set]
            kept_bonus = [(a, p) for (a, p) in bonus]
            if not kept_reg:
                result = None
            else:
                num = sum((p for _, p in kept_reg), Fraction(0)) + sum((p for _, p in kept_bonus), Fraction(0))
                den = sum((Fraction(a["max"]) for a, _ in kept_reg), Fraction(0))
                r = num / den * 100
                if r > 100:
                    r = Fraction(100)
                result = r
            cat_results.append((cat, result, dropped_ids))

        # total
        wsum = Fraction(0)
        wtot = 0
        for cat, res, _ in cat_results:
            if res is not None:
                wsum += res * cat["weight"]
                wtot += cat["weight"]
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
            for cat, res, _ in cat_results:
                if res is not None and res < cat["minimum"]:
                    idx = min(idx + 1, len(grades) - 1)
            grade = grades[idx]["grade"]

        out.append({
            "student": stu,
            "total": None if total is None else _round_tenths(total),
            "grade": grade,
            "categories": [
                {
                    "name": cat["name"],
                    "result": None if res is None else _round_tenths(res),
                    "dropped": dropped,
                }
                for cat, res, dropped in cat_results
            ],
        })
    return out
