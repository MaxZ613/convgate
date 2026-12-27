from fractions import Fraction
from datetime import date


def _d(s):
    y, m, d = s.split("-")
    return date(int(y), int(m), int(d))


def _round_tenths(x):
    # x is a Fraction representing percent; return nearest integer of tenths, half up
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

    out = []
    for s in students:
        # build per-category list of kept marks
        cat_results = {}  # name -> (points_sum_frac, max_sum) or None
        cat_dropped = {}
        cat_info = {}
        for c in categories:
            cname = c["name"]
            regular = []  # entries: (share, max, idx, aid, points)
            bonus = []    # entries: (points, aid)
            for a in assignments:
                if a["category"] != cname:
                    continue
                aid = a["id"]
                mk = mark_map.get((s, aid))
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
                else:
                    due = _d(a["due"])
                    if due < as_of:
                        pts = Fraction(0)
                    else:
                        continue
                mx = a["max"]
                if a["bonus"]:
                    bonus.append((pts, aid))
                else:
                    share = pts / mx
                    regular.append((share, mx, assign_index[aid], aid, pts))

            dropped = []
            kept_reg = list(regular)
            ndrop = c["drop"]
            # keep at least one regular mark
            ndrop = min(ndrop, max(len(regular) - 1, 0))
            if ndrop > 0:
                # sort so that the ones to drop come first:
                # lowest share first; among equal share, higher max first; then earlier index
                order = sorted(regular, key=lambda t: (t[0], -t[1], t[2]))
                to_drop = order[:ndrop]
                drop_ids = set(t[3] for t in to_drop)
                kept_reg = [t for t in regular if t[3] not in drop_ids]
                dropped = [t[3] for t in sorted(to_drop, key=lambda t: t[2])]
            cat_dropped[cname] = dropped

            if not regular:
                cat_results[cname] = None
                cat_info[cname] = None
                continue
            pts_sum = sum((t[4] for t in kept_reg), Fraction(0))
            pts_sum += sum((b[0] for b in bonus), Fraction(0))
            max_sum = sum((t[1] for t in kept_reg), 0)
            res = pts_sum / max_sum
            if res > 1:
                res = Fraction(1)
            cat_results[cname] = res
            cat_info[cname] = res

        # total
        wsum = Fraction(0)
        wtot = 0
        for c in categories:
            r = cat_results[c["name"]]
            if r is not None:
                wsum += r * c["weight"]
                wtot += c["weight"]
        if wtot == 0:
            total = None
            grade = None
        else:
            total_frac = wsum / wtot  # fraction in 0..1
            total_pct = total_frac * 100
            total = _round_tenths(total_pct)
            # grade
            gi = None
            for i, g in enumerate(grades):
                if g["from"] <= total_pct:
                    gi = i
                    break
            if gi is None:
                gi = len(grades) - 1
            for c in categories:
                r = cat_results[c["name"]]
                if r is not None and r * 100 < c["minimum"]:
                    gi = min(gi + 1, len(grades) - 1)
            grade = grades[gi]["grade"]

        cats_out = []
        for c in categories:
            r = cat_results[c["name"]]
            cats_out.append({
                "name": c["name"],
                "result": None if r is None else _round_tenths(r * 100),
                "dropped": cat_dropped[c["name"]],
            })
        out.append({
            "student": s,
            "total": total,
            "grade": grade,
            "categories": cats_out,
        })
    return out
