from datetime import datetime, date, timedelta

def solve(data):
    site = data["site"]
    rules = data["rules"]
    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    off_min = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    holidays = set(site["holidays"])
    ba = rules["break_after"]
    bm = rules["break_minutes"]
    wl = rules["weekly_limit"]
    npct = rules["night_percent"]
    opct = rules["overtime_percent"]
    hpct = rules["holiday_percent"]

    epoch = datetime(1970, 1, 1)
    base_date = date(1970, 1, 1)

    def parse(s):
        dt = datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                      int(s[11:13]), int(s[14:16]))
        return int((dt - epoch) // timedelta(minutes=1))

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    by_emp = {}
    for sh in data["shifts"]:
        by_emp.setdefault(sh["employee"], []).append((parse(sh["start"]), parse(sh["end"])))

    day_cache = {}

    def day_info(n):
        r = day_cache.get(n)
        if r is None:
            d = base_date + timedelta(days=n)
            wd = (d.weekday() + 1) % 7
            sunday = d - timedelta(days=wd)
            r = (sunday.isoformat(), d.isoformat() in holidays)
            day_cache[n] = r
        return r

    results = []
    for emp, shifts in by_emp.items():
        rate = rates[emp]
        shifts.sort()
        weeks = {}  # week -> [paid, ot, num, regular_count]
        for s, e in shifts:
            d = e - s
            paid_end = e - bm if d > ba else e
            for t in range(s, paid_end):
                m = t + off_min
                n, md = divmod(m, 1440)
                wk, hol = day_info(n)
                w = weeks.get(wk)
                if w is None:
                    w = [0, 0, 0, 0]
                    weeks[wk] = w
                w[0] += 1
                pct = 0
                if md < 360 or md >= 1320:
                    pct = npct
                if hol:
                    if hpct > pct:
                        pct = hpct
                else:
                    w[3] += 1
                    if w[3] > wl:
                        w[1] += 1
                        if opct > pct:
                            pct = opct
                w[2] += rate * (100 + pct)
        for wk, w in weeks.items():
            pay = (2 * w[2] + 6000) // 12000
            results.append({"week": wk, "employee": emp, "paid_minutes": w[0],
                            "overtime_minutes": w[1], "pay": pay})
    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
