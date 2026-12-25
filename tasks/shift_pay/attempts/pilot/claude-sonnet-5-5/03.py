from datetime import date

def solve(data):
    site = data["site"]
    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    offset = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    E = 719163  # ordinal of 1970-01-01

    def to_day(s):
        return date(int(s[0:4]), int(s[5:7]), int(s[8:10])).toordinal() - E

    holidays = set(to_day(h) for h in site["holidays"])

    rules = data["rules"]
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    limit = rules["weekly_limit"]
    night_p = rules["night_percent"]
    ot_p = rules["overtime_percent"]
    hol_p = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    def to_min(s):
        d = to_day(s)
        return d * 1440 + int(s[11:13]) * 60 + int(s[14:16])

    by_emp = {}
    for sh in data["shifts"]:
        by_emp.setdefault(sh["employee"], []).append((to_min(sh["start"]), to_min(sh["end"])))

    results = {}  # (week, emp) -> [paid, ot, num]
    for emp, shifts in by_emp.items():
        shifts.sort()
        rate = rates[emp]
        counts = {}  # week -> non-holiday paid minutes
        for s, e in shifts:
            paid_end = e
            if e - s > break_after:
                paid_end = e - break_minutes
            for m in range(s, paid_end):
                loc = m + offset
                day = loc // 1440
                mod = loc - day * 1440
                wk = day - (day + 4) % 7
                hol = day in holidays
                pct = 0
                if mod >= 1320 or mod < 360:
                    pct = night_p
                is_ot = False
                if hol:
                    if hol_p > pct:
                        pct = hol_p
                else:
                    c = counts.get(wk, 0) + 1
                    counts[wk] = c
                    if c > limit:
                        is_ot = True
                        if ot_p > pct:
                            pct = ot_p
                key = (wk, emp)
                r = results.get(key)
                if r is None:
                    r = [0, 0, 0]
                    results[key] = r
                r[0] += 1
                if is_ot:
                    r[1] += 1
                r[2] += rate * (100 + pct)

    den = 6000
    out = []
    for (wk, emp), (paid, ot, num) in results.items():
        pay = (2 * num + den) // (2 * den)
        wname = date.fromordinal(wk + E).isoformat()
        out.append({"week": wname, "employee": emp, "paid_minutes": paid,
                    "overtime_minutes": ot, "pay": pay})
    out.sort(key=lambda x: (x["week"], x["employee"]))
    return out
