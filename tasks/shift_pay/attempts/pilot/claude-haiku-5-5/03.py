from datetime import datetime, timedelta, date
from collections import defaultdict


def _parse_offset(s):
    sign = -1 if s[0] == '-' else 1
    hh = int(s[1:3])
    mm = int(s[4:6])
    return timedelta(minutes=sign * (hh * 60 + mm))


def solve(data):
    site = data["site"]
    rules = data["rules"]
    offset = _parse_offset(site["utc_offset"])
    holidays = {datetime.strptime(h, "%Y-%m-%d").date() for h in site["holidays"]}

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    fmt = "%Y-%m-%dT%H:%MZ"
    by_emp = defaultdict(list)
    for sh in data["shifts"]:
        s = datetime.strptime(sh["start"], fmt)
        e = datetime.strptime(sh["end"], fmt)
        by_emp[sh["employee"]].append((s, e))

    one_min = timedelta(minutes=1)
    # key: (week_date, employee) -> [paid, overtime, weighted_sum]
    agg = {}

    for emp, shifts in by_emp.items():
        rate = rates[emp]
        shifts.sort()
        nonhol = defaultdict(int)  # week -> non-holiday paid minutes so far
        for s, e in shifts:
            dur = (e - s) // one_min
            paid_n = dur - break_minutes if dur > break_after else dur
            for i in range(paid_n):
                utc_t = s + i * one_min
                local = utc_t + offset
                d = local.date()
                week = d - timedelta(days=(d.weekday() + 1) % 7)
                is_hol = d in holidays
                is_night = local.hour >= 22 or local.hour < 6

                if is_hol:
                    is_ot = False
                else:
                    nonhol[week] += 1
                    is_ot = nonhol[week] > weekly_limit

                pct = 0
                if is_hol:
                    pct = max(pct, hol_pct)
                if is_ot:
                    pct = max(pct, ot_pct)
                if is_night:
                    pct = max(pct, night_pct)

                key = (week, emp)
                rec = agg.get(key)
                if rec is None:
                    rec = [0, 0, 0]
                    agg[key] = rec
                rec[0] += 1
                if is_ot:
                    rec[1] += 1
                rec[2] += rate * (100 + pct)

    out = []
    for (week, emp) in sorted(agg.keys(), key=lambda k: (k[0], k[1])):
        paid, ot, S = agg[(week, emp)]
        pay = (2 * S + 6000) // 12000
        out.append({
            "week": week.isoformat(),
            "employee": emp,
            "paid_minutes": paid,
            "overtime_minutes": ot,
            "pay": pay,
        })
    return out
