from datetime import datetime, date, timedelta


def solve(data):
    base_dt = datetime(2000, 1, 1)
    base_date = date(2000, 1, 1)

    site = data["site"]
    rules = data["rules"]

    # UTC offset in minutes
    s = site["utc_offset"]
    sign = -1 if s[0] == '-' else 1
    hh, mm = s[1:].split(':')
    off = sign * (int(hh) * 60 + int(mm))

    # Holidays as local day indices (days since 2000-01-01)
    hol = set()
    for h in site["holidays"]:
        hd = datetime.strptime(h, "%Y-%m-%d").date()
        hol.add((hd - base_date).days)

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    # Group shifts by employee as absolute UTC minute intervals
    per_emp = {}
    for sh in data["shifts"]:
        st = datetime.strptime(sh["start"], "%Y-%m-%dT%H:%MZ")
        en = datetime.strptime(sh["end"], "%Y-%m-%dT%H:%MZ")
        s_min = (st - base_dt) // timedelta(minutes=1)
        e_min = (en - base_dt) // timedelta(minutes=1)
        per_emp.setdefault(sh["employee"], []).append((s_min, e_min))

    week_cache = {}

    def week_of(d):
        w = week_cache.get(d)
        if w is None:
            wd = (base_date + timedelta(days=d)).weekday()  # Mon=0..Sun=6
            since_sunday = (wd + 1) % 7
            w = d - since_sunday
            week_cache[d] = w
        return w

    agg = {}  # (week_start_day, emp) -> [paid, overtime, numerator]

    for emp, shifts in per_emp.items():
        shifts.sort()
        rate = rates[emp]
        reg_used = {}
        for (s_min, e_min) in shifts:
            dur = e_min - s_min
            if dur > break_after:
                pe = e_min - break_minutes
            else:
                pe = e_min
            for t in range(s_min, pe):
                L = t + off
                d = L // 1440
                m = L % 1440
                is_hol = d in hol
                wk = week_of(d)
                if is_hol:
                    ot = False
                else:
                    used = reg_used.get(wk, 0)
                    if used < weekly_limit:
                        reg_used[wk] = used + 1
                        ot = False
                    else:
                        ot = True
                night = (m >= 1320) or (m < 360)
                p = 0
                if night and night_pct > p:
                    p = night_pct
                if ot and ot_pct > p:
                    p = ot_pct
                if is_hol and hol_pct > p:
                    p = hol_pct
                key = (wk, emp)
                rec = agg.get(key)
                if rec is None:
                    rec = [0, 0, 0]
                    agg[key] = rec
                rec[0] += 1
                if ot:
                    rec[1] += 1
                rec[2] += rate * (100 + p)

    result = []
    for (wk, emp) in sorted(agg.keys()):
        paid, otm, num = agg[(wk, emp)]
        if paid <= 0:
            continue
        pay = (2 * num + 6000) // 12000
        result.append({
            "week": (base_date + timedelta(days=wk)).isoformat(),
            "employee": emp,
            "paid_minutes": paid,
            "overtime_minutes": otm,
            "pay": pay,
        })
    return result
