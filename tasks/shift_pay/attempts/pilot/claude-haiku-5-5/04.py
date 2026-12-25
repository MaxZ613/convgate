from datetime import datetime, timedelta, date


def solve(data):
    fmt = "%Y-%m-%dT%H:%MZ"
    site = data["site"]
    rules = data["rules"]

    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    hh = int(off[1:3])
    mm = int(off[4:6])
    offd = timedelta(minutes=sign * (hh * 60 + mm))

    hol = set(date.fromisoformat(h) for h in site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    by_emp = {eid: [] for eid in rates}
    for s in data["shifts"]:
        by_emp[s["employee"]].append(s)

    result = []
    for eid, shs in by_emp.items():
        if not shs:
            continue
        rate = rates[eid]
        shs = sorted(shs, key=lambda s: s["start"])
        counters = {}
        agg = {}
        for s in shs:
            st = datetime.strptime(s["start"], fmt)
            en = datetime.strptime(s["end"], fmt)
            L = int((en - st).total_seconds()) // 60
            if L > break_after:
                cnt = L - break_minutes
            else:
                cnt = L
            loc = st + offd
            for k in range(cnt):
                m = loc + timedelta(minutes=k)
                d = m.date()
                wk = d - timedelta(days=(d.weekday() + 1) % 7)
                is_h = d in hol
                night = (m.hour < 6) or (m.hour >= 22)
                if is_h:
                    ot = False
                else:
                    c = counters.get(wk, 0)
                    ot = c >= weekly_limit
                    counters[wk] = c + 1
                cands = []
                if night:
                    cands.append(night_pct)
                if ot:
                    cands.append(ot_pct)
                if is_h:
                    cands.append(hol_pct)
                pct = max(cands) if cands else 0
                a = agg.setdefault(wk, [0, 0, 0])
                a[0] += 1
                a[1] += 1 if ot else 0
                a[2] += rate * (100 + pct)
        for wk, (p, o, t) in agg.items():
            pay = (2 * t + 6000) // 12000
            result.append({
                "week": wk.isoformat(),
                "employee": eid,
                "paid_minutes": p,
                "overtime_minutes": o,
                "pay": pay,
            })

    result.sort(key=lambda r: (r["week"], r["employee"]))
    return result
