from datetime import datetime, timedelta, date


def solve(data):
    site = data["site"]
    rules = data["rules"]

    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    hh = int(off[1:3])
    mm = int(off[4:6])
    offset = timedelta(minutes=sign * (hh * 60 + mm))

    hol = {date.fromisoformat(h) for h in site["holidays"]}

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    by_emp = {}
    for sh in data["shifts"]:
        by_emp.setdefault(sh["employee"], []).append(sh)

    fmt = "%Y-%m-%dT%H:%MZ"
    results = {}  # (week_date, emp) -> [paid, ot, S]

    for emp, shs in by_emp.items():
        rate = rates[emp]
        parsed = []
        for sh in shs:
            s = datetime.strptime(sh["start"], fmt)
            e = datetime.strptime(sh["end"], fmt)
            parsed.append((s, e))
        parsed.sort(key=lambda p: p[0])

        counter = {}  # week -> non-holiday paid minutes so far

        for s, e in parsed:
            dur = int((e - s).total_seconds() // 60)
            if dur > break_after:
                npaid = dur - break_minutes
            else:
                npaid = dur
            for i in range(npaid):
                u = s + timedelta(minutes=i)
                loc = u + offset
                d = loc.date()
                wk = d - timedelta(days=(d.weekday() + 1) % 7)
                is_hol = d in hol
                is_night = loc.hour >= 22 or loc.hour < 6

                key = (wk, emp)
                rec = results.get(key)
                if rec is None:
                    rec = [0, 0, 0]
                    results[key] = rec

                cnt = counter.get(wk, 0)
                is_ot = False
                if not is_hol:
                    is_ot = cnt >= weekly_limit
                    counter[wk] = cnt + 1

                pct = 0
                if is_night:
                    pct = max(pct, night_pct)
                if is_ot:
                    pct = max(pct, ot_pct)
                if is_hol:
                    pct = max(pct, hol_pct)

                rec[0] += 1
                if is_ot:
                    rec[1] += 1
                rec[2] += rate * (100 + pct)

    out_items = []
    for (wk, emp), (paid, ot, S) in results.items():
        if paid > 0:
            pay = (2 * S + 6000) // 12000
            out_items.append((wk, emp, paid, ot, pay))

    out_items.sort(key=lambda x: (x[0], x[1]))

    return [
        {
            "week": wk.isoformat(),
            "employee": emp,
            "paid_minutes": paid,
            "overtime_minutes": ot,
            "pay": pay,
        }
        for wk, emp, paid, ot, pay in out_items
    ]
