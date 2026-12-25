from datetime import date

def solve(data):
    site = data["site"]
    rules = data["rules"]
    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    off_min = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    base = date(1970, 1, 1).toordinal()
    holidays = set()
    for h in site["holidays"]:
        holidays.add(date(int(h[0:4]), int(h[5:7]), int(h[8:10])).toordinal() - base)

    def parse(s):
        d = date(int(s[0:4]), int(s[5:7]), int(s[8:10])).toordinal() - base
        return d * 1440 + int(s[11:13]) * 60 + int(s[14:16])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    limit = rules["weekly_limit"]
    night_p = rules["night_percent"]
    ot_p = rules["overtime_percent"]
    hol_p = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    by_emp = {}
    for s in data["shifts"]:
        by_emp.setdefault(s["employee"], []).append((parse(s["start"]), parse(s["end"])))

    results = []
    for emp, shifts in by_emp.items():
        rate = rates[emp]
        shifts.sort()
        counters = {}   # week -> non-holiday paid minutes count
        acc = {}        # week -> [paid, overtime, numerator]
        for st, en in shifts:
            dur = en - st
            paid_end = en
            if dur > break_after:
                paid_end = en - break_minutes
            for m in range(st, paid_end):
                L = m + off_min
                day = L // 1440
                mod = L % 1440
                wk = day - (day + 4) % 7
                rec = acc.get(wk)
                if rec is None:
                    rec = [0, 0, 0]
                    acc[wk] = rec
                rec[0] += 1
                pct = 0
                if mod >= 1320 or mod < 360:
                    pct = night_p
                if day in holidays:
                    if hol_p > pct:
                        pct = hol_p
                else:
                    c = counters.get(wk, 0) + 1
                    counters[wk] = c
                    if c > limit:
                        rec[1] += 1
                        if ot_p > pct:
                            pct = ot_p
                rec[2] += rate * (100 + pct)
        for wk, (paid, ot, num) in acc.items():
            pay = (2 * num + 6000) // 12000
            wd = date.fromordinal(wk + base).isoformat()
            results.append({"week": wd, "employee": emp, "paid_minutes": paid,
                            "overtime_minutes": ot, "pay": pay})
    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
