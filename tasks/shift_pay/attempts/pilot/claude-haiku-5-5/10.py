from datetime import datetime, date, timedelta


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

    # Group shifts per employee: list of (site_start_datetime, paid_minutes)
    per_emp = {}
    for sh in data["shifts"]:
        s = datetime.strptime(sh["start"], "%Y-%m-%dT%H:%MZ")
        e = datetime.strptime(sh["end"], "%Y-%m-%dT%H:%MZ")
        length = int((e - s) // timedelta(minutes=1))
        if length > break_after:
            paid = length - break_minutes
        else:
            paid = length
        per_emp.setdefault(sh["employee"], []).append((s + delta, paid))

    results = []

    for emp in per_emp:
        rate = rates[emp]
        shifts = sorted(per_emp[emp], key=lambda x: x[0])

        # week -> [paid, overtime, S, nonholiday_counter]
        acc = {}

        for start, paid in shifts:
            t = start
            step = timedelta(minutes=1)
            for _ in range(paid):
                d = t.date()
                wk = d - timedelta(days=(d.weekday() + 1) % 7)
                rec = acc.get(wk)
                if rec is None:
                    rec = [0, 0, 0, 0]
                    acc[wk] = rec
                mod = t.hour * 60 + t.minute
                hol = d in holidays
                night = (mod >= 22 * 60) or (mod < 6 * 60)
                if hol:
                    ot = False
                else:
                    ot = rec[3] >= weekly_limit
                    rec[3] += 1
                p = 0
                if night and night_pct > p:
                    p = night_pct
                if ot and ot_pct > p:
                    p = ot_pct
                if hol and hol_pct > p:
                    p = hol_pct
                rec[0] += 1
                if ot:
                    rec[1] += 1
                rec[2] += rate * (100 + p)
                t += step

        for wk, (pm, otm, S, _) in acc.items():
            if pm == 0:
                continue
            pay = (2 * S + 6000) // 12000
            results.append({
                "week": wk.isoformat(),
                "employee": emp,
                "paid_minutes": pm,
                "overtime_minutes": otm,
                "pay": pay,
            })

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
