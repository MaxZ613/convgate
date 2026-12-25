from datetime import datetime, timedelta, date


def solve(data):
    site = data["site"]
    rules = data["rules"]

    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    hh = int(off[1:3])
    mm = int(off[4:6])
    offset = timedelta(minutes=sign * (hh * 60 + mm))

    hol = set(date.fromisoformat(h) for h in site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    groups = {}
    for sh in data["shifts"]:
        s = datetime.strptime(sh["start"], "%Y-%m-%dT%H:%MZ")
        e = datetime.strptime(sh["end"], "%Y-%m-%dT%H:%MZ")
        groups.setdefault(sh["employee"], []).append((s, e))

    # (week, employee) -> [paid, overtime, numerator]
    agg = {}

    for emp, lst in groups.items():
        lst.sort()
        rate = rates[emp]
        counters = {}
        for s, e in lst:
            L = int((e - s).total_seconds() // 60)
            if L > break_after:
                paid_n = L - break_minutes
            else:
                paid_n = L
            start_site = s + offset
            for i in range(paid_n):
                t = start_site + timedelta(minutes=i)
                d = t.date()
                wk = d - timedelta(days=(d.weekday() + 1) % 7)
                key = wk.isoformat()
                is_h = d in hol
                is_n = t.hour >= 22 or t.hour < 6
                is_ot = False
                if not is_h:
                    c = counters.get(key, 0)
                    if c < weekly_limit:
                        counters[key] = c + 1
                    else:
                        is_ot = True
                p = 0
                if is_n:
                    p = max(p, night_pct)
                if is_ot:
                    p = max(p, ot_pct)
                if is_h:
                    p = max(p, hol_pct)
                rec = agg.get((key, emp))
                if rec is None:
                    rec = [0, 0, 0]
                    agg[(key, emp)] = rec
                rec[0] += 1
                if is_ot:
                    rec[1] += 1
                rec[2] += rate * (100 + p)

    out = []
    for (key, emp) in sorted(agg.keys()):
        paid, ot, N = agg[(key, emp)]
        pay = (2 * N + 6000) // 12000
        out.append({
            "week": key,
            "employee": emp,
            "paid_minutes": paid,
            "overtime_minutes": ot,
            "pay": pay,
        })
    return out
