from datetime import datetime, date, timedelta

def solve(data):
    site = data["site"]
    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    offm = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    epoch = date(1970, 1, 1)
    hol = set((date.fromisoformat(h) - epoch).days for h in site["holidays"])
    r = data["rules"]
    ba = r["break_after"]
    bm = r["break_minutes"]
    wl = r["weekly_limit"]
    np_ = r["night_percent"]
    op = r["overtime_percent"]
    hp = r["holiday_percent"]

    def parse(s):
        dt = datetime.strptime(s, "%Y-%m-%dT%H:%MZ")
        return (dt - datetime(1970, 1, 1)).days * 1440 + (dt - datetime(1970, 1, 1)).seconds // 60

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    by_emp = {}
    for s in data["shifts"]:
        by_emp.setdefault(s["employee"], []).append((parse(s["start"]), parse(s["end"])))

    results = []
    for emp, shifts in by_emp.items():
        rate = rates[emp]
        shifts.sort()
        regular = {}   # week start day -> non-holiday paid count
        stats = {}     # week -> [paid, ot, sum]
        for st, en in shifts:
            dur = en - st
            paid_end = en - bm if dur > ba else en
            for t in range(st, paid_end):
                loc = t + offm
                day = loc // 1440
                mod = loc % 1440
                wk = (day + 4) // 7 * 7 - 4
                rec = stats.get(wk)
                if rec is None:
                    rec = stats[wk] = [0, 0, 0]
                rec[0] += 1
                pct = 0
                if mod >= 1320 or mod < 360:
                    pct = np_
                if day in hol:
                    if hp > pct:
                        pct = hp
                else:
                    c = regular.get(wk, 0)
                    regular[wk] = c + 1
                    if c >= wl:
                        rec[1] += 1
                        if op > pct:
                            pct = op
                rec[2] += rate * (100 + pct)
        for wk, (paid, ot, sm) in stats.items():
            if paid > 0:
                pay = (2 * sm + 6000) // 12000
                wd = (epoch + timedelta(days=wk)).isoformat()
                results.append({"week": wd, "employee": emp, "paid_minutes": paid,
                                "overtime_minutes": ot, "pay": pay})
    results.sort(key=lambda x: (x["week"], x["employee"]))
    return results
