from datetime import datetime, timedelta, date


def solve(data):
    site = data["site"]
    rules = data["rules"]

    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    hh = int(off[1:3])
    mm = int(off[4:6])
    delta = timedelta(minutes=sign * (hh * 60 + mm))

    holidays = set(date.fromisoformat(h) for h in site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    fmt = "%Y-%m-%dT%H:%MZ"
    parsed = []
    for sh in data["shifts"]:
        s = datetime.strptime(sh["start"], fmt)
        e = datetime.strptime(sh["end"], fmt)
        parsed.append((s, e, sh["employee"]))
    parsed.sort(key=lambda x: (x[0], x[2]))

    counters = {}   # (emp, week) -> regular minutes used
    acc = {}        # (week, emp) -> [paid, overtime, numerator]

    for s, e, emp in parsed:
        L = int((e - s).total_seconds() // 60)
        brk = break_minutes if L > break_after else 0
        paid = L - brk
        rate = rates[emp]
        for m in range(paid):
            u = s + timedelta(minutes=m)
            t = u + delta
            d = t.date()
            wd = (d.weekday() + 1) % 7
            week = d - timedelta(days=wd)

            is_hol = d in holidays
            mod = t.hour * 60 + t.minute
            is_night = mod >= 1320 or mod < 360

            is_ot = False
            if not is_hol:
                key = (emp, week)
                used = counters.get(key, 0)
                if used < weekly_limit:
                    counters[key] = used + 1
                else:
                    is_ot = True

            cands = []
            if is_hol:
                cands.append(hol_pct)
            if is_ot:
                cands.append(ot_pct)
            if is_night:
                cands.append(night_pct)
            pct = max(cands) if cands else 0

            key2 = (week, emp)
            if key2 not in acc:
                acc[key2] = [0, 0, 0]
            rec = acc[key2]
            rec[0] += 1
            if is_ot:
                rec[1] += 1
            rec[2] += rate * (100 + pct)

    result = []
    for (week, emp) in sorted(acc.keys(), key=lambda k: (k[0], k[1])):
        paid_n, ot_n, num = acc[(week, emp)]
        if paid_n <= 0:
            continue
        pay = (2 * num + 6000) // 12000
        result.append({
            "week": week.isoformat(),
            "employee": emp,
            "paid_minutes": paid_n,
            "overtime_minutes": ot_n,
            "pay": pay,
        })
    return result
