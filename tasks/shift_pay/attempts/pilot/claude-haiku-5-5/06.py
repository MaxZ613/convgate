from datetime import date, datetime


def solve(data):
    site = data["site"]
    rules = data["rules"]

    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    hh = int(off[1:3])
    mm = int(off[4:6])
    offmin = sign * (hh * 60 + mm)

    EPOCH = date(1970, 1, 1).toordinal()

    def tomin(s):
        dt = datetime.strptime(s, "%Y-%m-%dT%H:%MZ")
        return (dt.date().toordinal() - EPOCH) * 1440 + dt.hour * 60 + dt.minute

    hol = set(date.fromisoformat(h).toordinal() - EPOCH for h in site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    by_emp = {}
    for sh in data["shifts"]:
        by_emp.setdefault(sh["employee"], []).append(
            (tomin(sh["start"]), tomin(sh["end"])))

    results = []
    for emp, lst in by_emp.items():
        rate = rates[emp]
        lst.sort()
        cnt = {}  # week start day -> non-holiday paid minutes so far
        agg = {}  # week start day -> [paid, overtime, N]
        for (us, ue) in lst:
            s = us + offmin
            dur = ue - us
            if dur > break_after:
                paidlen = dur - break_minutes
            else:
                paidlen = dur
            for i in range(paidlen):
                t = s + i
                day = t // 1440
                mod = t % 1440
                wk = day - ((day + 4) % 7)
                is_hol = day in hol
                night = mod < 360 or mod >= 1320
                if is_hol:
                    is_ot = False
                else:
                    c = cnt.get(wk, 0)
                    is_ot = c >= limit
                    cnt[wk] = c + 1
                cands = []
                if night:
                    cands.append(night_pct)
                if is_ot:
                    cands.append(ot_pct)
                if is_hol:
                    cands.append(hol_pct)
                p = max(cands) if cands else 0
                a = agg.get(wk)
                if a is None:
                    a = [0, 0, 0]
                    agg[wk] = a
                a[0] += 1
                if is_ot:
                    a[1] += 1
                a[2] += rate * (100 + p)
        for wk, (paid, ot, N) in agg.items():
            if paid == 0:
                continue
            pay = (2 * N + 6000) // 12000
            results.append({
                "week": date.fromordinal(wk + EPOCH).isoformat(),
                "employee": emp,
                "paid_minutes": paid,
                "overtime_minutes": ot,
                "pay": pay,
            })

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
