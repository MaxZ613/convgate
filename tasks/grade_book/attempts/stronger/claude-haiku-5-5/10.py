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

    out = []
    for stu in students:
        # build per-category lists of entries
        cat_entries = {c["name"]: [] for c in categories}
        for a in assignments:
            key = (stu, a["id"])
            m = mark_map.get(key)
            due = _d(a["due"])
            if m is not None:
                if m["excused"]:
                    continue
                pts = Fraction(m["points"])
                sub = _d(m["submitted"])
                if sub > due:
                    days = (sub - due).days
                    ded = Fraction(late_pct * days * a["max"], 100)
                    cap = Fraction(m["points"], 2)
                    if ded > cap:
                        ded = cap
                    pts = pts - ded
                entry_pts = pts
            else:
                if due < as_of:
                    entry_pts = Fraction(0)
                else:
                    continue
            cat_entries[a["category"]].append({
                "id": a["id"],
                "pts": entry_pts,
                "max": a["max"],
                "bonus": a["bonus"],
                "idx": assign_index[a["id"]],
            })

        cat_results = []
        for c in categories:
            name = c["name"]
            entries = cat_entries[name]
            regular = [e for e in entries if not e["bonus"]]
            dropped_ids = []
            kept = list(entries)
            if regular:
                k = c["drop"]
                if k >= len(regular):
                    k = len(regular) - 1
                if k > 0:
                    # sort regular by share asc, then max desc, then index asc
                    order = sorted(
                        regular,
                        key=lambda e: (e["pts"] / e["max"], -e["max"], e["idx"]),
                    )
                    to_drop = order[:k]
                    drop_set = set(id(e) for e in to_drop)
                    kept = [e for e in entries if id(e) not in drop_set]
                    dropped_ids = [e["id"] for e in sorted(to_drop, key=lambda e: e["idx"])]
            kept_regular = [e for e in kept if not e["bonus"]]
            if not kept_regular:
                result = None
            else:
                num = sum((e["pts"] for e in kept), Fraction(0))
                den = sum((Fraction(e["max"]) for e in kept_regular), Fraction(0))
                r = num / den * 100
                if r > 100:
                    r = Fraction(100)
                result = r
            cat_results.append({
                "name": name,
                "weight": c["weight"],
                "minimum": c["minimum"],
                "result": result,
                "dropped": dropped_ids,
            })

        wsum = Fraction(0)
        wtot = Fraction(0)
        for cr in cat_results:
            if cr["result"] is not None:
                wsum += cr["weight"] * cr["result"]
                wtot += cr["weight"]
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
            for cr in cat_results:
                if cr["result"] is not None and cr["result"] < cr["minimum"]:
                    idx = min(idx + 1, len(grades) - 1)
            grade = grades[idx]["grade"]

        out.append({
            "student": stu,
            "total": None if total is None else _round_tenths(total),
            "grade": grade,
            "categories": [
                {
                    "name": cr["name"],
                    "result": None if cr["result"] is None else _round_tenths(cr["result"]),
                    "dropped": cr["dropped"],
                }
                for cr in cat_results
            ],
        })
    return out
