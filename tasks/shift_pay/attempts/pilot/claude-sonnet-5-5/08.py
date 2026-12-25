from datetime import date, timedelta

def solve(data):
    EPOCH = date(1970, 1, 1).toordinal()

    def parse(s):
        y = int(s[0:4]); mo = int(s[5:7]); d = int(s[8:10])
        h = int(s[11:13]); mi = int(s[14:16])
        days = date(y, mo, d).toordinal() - EPOCH
        return days * 1440 + h * 60 + mi

    off = data["site"]["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    offset = sign * (int(off[1:3]) * 60 + int(off[4:6]))

    holidays = set()
    for h in data["site"]["holidays"]:
        holidays.add(date(int(h[0:4]), int(h[5:7]), int(h[8:10])).toordinal() - EPOCH)

    r = data["rules"]
    break_after = r["break_after"]
    break_minutes = r["break_minutes"]
    limit = r["weekly_limit"]
    night_p = r["night_percent"]
    ot_p = r["overtime_percent"]
    hol_p = r["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    by_emp = {}
    for s in data["shifts"]:
        by_emp.setdefault(s["employee"], []).append((parse(s["start"]), parse(s["end"])))

    results = []
    for emp, shifts in by_emp.items():
        shifts.sort()
        rate = rates[emp]
        weeks = {}  # week_start_day -> [paid, ot, num, regular_count]
        for st, en in shifts:
            paid_end = en
            if en - st > break_after:
                paid_end = en - break_minutes
            for t in range(st, paid_end):
                local = t + offset
                day = local // 1440
                mod = local % 1440
                wk = day - (day + 4) % 7
                w = weeks.get(wk)
                if w is None:
                    w = [0, 0, 0, 0]
                    weeks[wk] = w
                pct = 0
                if mod < 360 or mod >= 1320:
                    pct = night_p
                if day in holidays:
                    if hol_p > pct:
                        pct = hol_p
                else:
                    w[3] += 1
                    if w[3] > limit:
                        w[1] += 1
                        if ot_p > pct:
                            pct = ot_p
                w[0] += 1
                w[2] += rate * (100 + pct)
        for wk, w in weeks.items():
            if w[0] > 0:
                pay = (w[2] * 2 + 6000) // 12000
                ws = (date(1970, 1, 1) + timedelta(days=wk)).isoformat()
                results.append({"week": ws, "employee": emp, "paid_minutes": w[0],
                                "overtime_minutes": w[1], "pay": pay})
    results.sort(key=lambda x: (x["week"], x["employee"]))
    return results
