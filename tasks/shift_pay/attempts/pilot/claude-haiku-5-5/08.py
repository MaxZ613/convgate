from datetime import date


_EPOCH_ORD = date(1970, 1, 1).toordinal()


def _parse_utc(s):
    d = date(int(s[0:4]), int(s[5:7]), int(s[8:10]))
    h = int(s[11:13])
    mi = int(s[14:16])
    return (d.toordinal() - _EPOCH_ORD) * 1440 + h * 60 + mi


def solve(data):
    site = data["site"]
    rules = data["rules"]
    off_s = site["utc_offset"]
    sign = -1 if off_s[0] == "-" else 1
    off = sign * (int(off_s[1:3]) * 60 + int(off_s[4:6]))

    holidays = set(date.fromisoformat(h).toordinal() for h in site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    by_emp = {eid: [] for eid in rates}
    for sh in data["shifts"]:
        by_emp[sh["employee"]].append(
            (_parse_utc(sh["start"]), _parse_utc(sh["end"]))
        )

    results = []

    for eid in rates:
        rate = rates[eid]
        shifts = sorted(by_emp[eid])
        # week_ord -> [paid, overtime, numerator, nonholiday_count]
        acc = {}

        for s, e in shifts:
            duration = e - s
            if duration > break_after:
                paid_end = e - break_minutes
            else:
                paid_end = e
            for t in range(s, paid_end):
                L = t + off
                day_ord = L // 1440 + _EPOCH_ORD
                mod = L % 1440
                night = mod >= 1320 or mod < 360
                holiday = day_ord in holidays
                wd = (day_ord - _EPOCH_ORD + 4) % 7
                week = day_ord - wd

                a = acc.get(week)
                if a is None:
                    a = [0, 0, 0, 0]
                    acc[week] = a

                a[0] += 1
                ot = False
                if not holiday:
                    idx = a[3]
                    a[3] += 1
                    ot = idx >= weekly_limit
                if ot:
                    a[1] += 1

                p = 0
                if night and night_pct > p:
                    p = night_pct
                if ot and ot_pct > p:
                    p = ot_pct
                if holiday and hol_pct > p:
                    p = hol_pct
                a[2] += rate * (100 + p)

        for week, a in acc.items():
            if a[0] <= 0:
                continue
            pay = (2 * a[2] + 6000) // 12000
            results.append({
                "week": date.fromordinal(week).isoformat(),
                "employee": eid,
                "paid_minutes": a[0],
                "overtime_minutes": a[1],
                "pay": pay,
            })

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
