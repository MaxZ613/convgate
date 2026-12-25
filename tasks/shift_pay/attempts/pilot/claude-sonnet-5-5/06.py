from datetime import date, timedelta

def solve(data):
    site = data["site"]
    rules = data["rules"]
    off = site["utc_offset"]
    sign = -1 if off[0] == "-" else 1
    offset = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    epoch = date(1970, 1, 1).toordinal()

    def parse(s):
        y, mo, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
        h, mi = int(s[11:13]), int(s[14:16])
        return (date(y, mo, d).toordinal() - epoch) * 1440 + h * 60 + mi

    hol = set()
    for h in site["holidays"]:
        hol.add(date(int(h[0:4]), int(h[5:7]), int(h[8:10])).toordinal() - epoch)

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    ba = rules["break_after"]
    bm = rules["break_minutes"]
    lim = rules["weekly_limit"]
    npct = rules["night_percent"]
    opct = rules["overtime_percent"]
    hpct = rules["holiday_percent"]

    by_emp = {}
    for s in data["shifts"]:
        by_emp.setdefault(s["employee"], []).append((parse(s["start"]), parse(s["end"])))

    result = {}  # (week_day, emp) -> [paid, ot, num]
    for emp, shifts in by_emp.items():
        shifts.sort()
        rate = rates[emp]
        counters = {}
        for st, en in shifts:
            d = en - st
            paid_end = en - bm if d > ba else en
            for t in range(st, paid_end):
                loc = t + offset
                day = loc // 1440
                mod = loc % 1440
                wk = day - (day + 4) % 7
                key = (wk, emp)
                rec = result.get(key)
                if rec is None:
                    rec = [0, 0, 0]
                    result[key] = rec
                rec[0] += 1
                pct = 0
                if mod < 360 or mod >= 1320:
                    pct = npct
                if day in hol:
                    pct = max(pct, hpct)
                else:
                    c = counters.get(wk, 0)
                    counters[wk] = c + 1
                    if c >= lim:
                        rec[1] += 1
                        pct = max(pct, opct)
                rec[2] += rate * (100 + pct)

    out = []
    for (wk, emp) in sorted(result.keys(), key=lambda k: (k[0], k[1])):
        paid, ot, num = result[(wk, emp)]
        pay = (num + 3000) // 6000
        wd = date.fromordinal(wk + epoch)
        out.append({
            "week": wd.isoformat(),
            "employee": emp,
            "paid_minutes": paid,
            "overtime_minutes": ot,
            "pay": pay,
        })
    return out
