from datetime import datetime, date, timedelta


def solve(data):
    site = data["site"]
    rules = data["rules"]

    off_s = site["utc_offset"]
    sign = -1 if off_s.startswith("-") else 1
    body = off_s[1:] if off_s[0] in "+-" else off_s
    hh, mm = body.split(":")
    offset = timedelta(minutes=sign * (int(hh) * 60 + int(mm)))

    holidays = {date.fromisoformat(h) for h in site["holidays"]}

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    shifts = sorted(
        data["shifts"],
        key=lambda s: datetime.strptime(s["start"], "%Y-%m-%dT%H:%MZ"),
    )

    agg = {}   # (week_str, emp) -> [paid, ot, num]
    used = {}  # (emp, week_date) -> regular minutes used

    for s in shifts:
        emp = s["employee"]
        rate = rates[emp]
        start_utc = datetime.strptime(s["start"], "%Y-%m-%dT%H:%MZ")
        end_utc = datetime.strptime(s["end"], "%Y-%m-%dT%H:%MZ")
        D = int((end_utc - start_utc).total_seconds() // 60)
        brk = break_minutes if D > break_after else 0
        paid = D - brk
        local = start_utc + offset

        for i in range(paid):
            t = local + timedelta(minutes=i)
            d = t.date()
            hol = d in holidays
            mins = t.hour * 60 + t.minute
            night = mins >= 1320 or mins < 360
            days_since_sun = (d.weekday() + 1) % 7
            wk = d - timedelta(days=days_since_sun)

            is_ot = False
            if not hol:
                key = (emp, wk)
                u = used.get(key, 0)
                if u < weekly_limit:
                    used[key] = u + 1
                else:
                    is_ot = True

            pct = 0
            if night:
                pct = max(pct, night_pct)
            if hol:
                pct = max(pct, hol_pct)
            if is_ot:
                pct = max(pct, ot_pct)

            k = (wk.isoformat(), emp)
            if k not in agg:
                agg[k] = [0, 0, 0]
            rec = agg[k]
            rec[0] += 1
            if is_ot:
                rec[1] += 1
            rec[2] += rate * (100 + pct)

    out = []
    for (wk, emp), (pm, om, num) in agg.items():
        out.append({
            "week": wk,
            "employee": emp,
            "paid_minutes": pm,
            "overtime_minutes": om,
            "pay": (num + 3000) // 6000,
        })
    out.sort(key=lambda r: (r["week"], r["employee"]))
    return out
