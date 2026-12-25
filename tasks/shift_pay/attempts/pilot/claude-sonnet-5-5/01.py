from datetime import datetime, date, timedelta

def solve(data):
    EP = datetime(1970, 1, 1)

    def parse(s):
        dt = datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13]), int(s[14:16]))
        return (dt - EP) // timedelta(minutes=1)

    off = data["site"]["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    offset = sign * (int(off[1:3]) * 60 + int(off[4:6]))

    hol = set()
    for h in data["site"]["holidays"]:
        d = date(int(h[0:4]), int(h[5:7]), int(h[8:10]))
        hol.add((d - date(1970, 1, 1)).days)

    r = data["rules"]
    ba = r["break_after"]
    bm = r["break_minutes"]
    wl = r["weekly_limit"]
    npct = r["night_percent"]
    opct = r["overtime_percent"]
    hpct = r["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    by_emp = {}
    for s in data["shifts"]:
        by_emp.setdefault(s["employee"], []).append((parse(s["start"]), parse(s["end"])))

    results = []
    for emp, shifts in by_emp.items():
        shifts.sort()
        rate = rates[emp]
        # week -> [paid, ot, nonhol_count, sum]
        weeks = {}
        for st, en in shifts:
            dur = en - st
            paid_end = en - bm if dur > ba else en
            for u in range(st, paid_end):
                t = u + offset
                d = t // 1440
                m = t - d * 1440
                wk = d - (d + 4) % 7
                w = weeks.get(wk)
                if w is None:
                    w = [0, 0, 0, 0]
                    weeks[wk] = w
                w[0] += 1
                pct = 0
                if m >= 1320 or m < 360:
                    pct = npct
                if d in hol:
                    if hpct > pct:
                        pct = hpct
                else:
                    if w[2] >= wl:
                        w[1] += 1
                        if opct > pct:
                            pct = opct
                    w[2] += 1
                w[3] += rate * (100 + pct)
        for wk, w in weeks.items():
            if w[0] > 0:
                S = w[3]
                pay = (2 * S + 6000) // 12000
                wd = date.fromordinal(wk + 719163).isoformat()
                results.append((wd, emp, w[0], w[1], pay))

    results.sort(key=lambda x: (x[0], x[1]))
    return [{"week": a, "employee": b, "paid_minutes": c, "overtime_minutes": d, "pay": e}
            for a, b, c, d, e in results]
