from datetime import date

def solve(data):
    off = data["site"]["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    offset = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    hol = set()
    for h in data["site"]["holidays"]:
        y, m, d = int(h[0:4]), int(h[5:7]), int(h[8:10])
        hol.add(date(y, m, d).toordinal())
    r = data["rules"]
    break_after = r["break_after"]
    break_minutes = r["break_minutes"]
    limit = r["weekly_limit"]
    night_p = r["night_percent"]
    ot_p = r["overtime_percent"]
    hol_p = r["holiday_percent"]
    rates = {e["id"]: e["rate"] for e in data["employees"]}

    def parse(s):
        y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
        hh, mi = int(s[11:13]), int(s[14:16])
        return date(y, m, d).toordinal() * 1440 + hh * 60 + mi

    by_emp = {}
    for s in data["shifts"]:
        by_emp.setdefault(s["employee"], []).append((parse(s["start"]), parse(s["end"])))

    results = {}  # (week_ordinal, emp) -> [paid, ot, num]
    for emp, shifts in by_emp.items():
        shifts.sort()
        rate = rates[emp]
        counters = {}
        for st, en in shifts:
            paid_end = en
            if en - st > break_after:
                paid_end = en - break_minutes
            for t in range(st, paid_end):
                local = t + offset
                day = local // 1440
                mod = local % 1440
                wd = (date.fromordinal(day).weekday() + 1) % 7 if False else (day + 0)  # placeholder
                # weekday computed below
                dow = (date.fromordinal(day).weekday() + 1) % 7
                week = day - dow
                is_hol = day in hol
                pct = 0
                if mod >= 1320 or mod < 360:
                    pct = night_p
                is_ot = False
                if is_hol:
                    if hol_p > pct:
                        pct = hol_p
                else:
                    c = counters.get(week, 0) + 1
                    counters[week] = c
                    if c > limit:
                        is_ot = True
                        if ot_p > pct:
                            pct = ot_p
                key = (week, emp)
                rec = results.get(key)
                if rec is None:
                    rec = [0, 0, 0]
                    results[key] = rec
                rec[0] += 1
                if is_ot:
                    rec[1] += 1
                rec[2] += rate * (100 + pct)

    out = []
    for (week, emp) in sorted(results, key=lambda k: (k[0], k[1])):
        paid, ot, num = results[(week, emp)]
        pay = (num + 3000) // 6000
        out.append({
            "week": date.fromordinal(week).isoformat(),
            "employee": emp,
            "paid_minutes": paid,
            "overtime_minutes": ot,
            "pay": pay,
        })
    return out
