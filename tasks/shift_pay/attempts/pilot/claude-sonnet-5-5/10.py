from datetime import date

def solve(data):
    site = data["site"]
    rules = data["rules"]
    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    off_min = sign * (int(off[1:3]) * 60 + int(off[4:6]))

    def parse_date(s):
        return date(int(s[0:4]), int(s[5:7]), int(s[8:10])).toordinal()

    def parse_ts(s):
        d = parse_date(s[:10])
        return d * 1440 + int(s[11:13]) * 60 + int(s[14:16])

    holidays = set(parse_date(h) for h in site["holidays"])
    rate = {e["id"]: e["rate"] for e in data["employees"]}

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    limit = rules["weekly_limit"]
    night_p = rules["night_percent"]
    ot_p = rules["overtime_percent"]
    hol_p = rules["holiday_percent"]

    shifts = []
    for s in data["shifts"]:
        st = parse_ts(s["start"]) + off_min
        en = parse_ts(s["end"]) + off_min
        shifts.append((s["employee"], st, en))
    shifts.sort(key=lambda x: (x[0], x[1]))

    reg_count = {}   # (emp, week) -> non-holiday paid minutes so far
    paid = {}
    ot_min = {}
    num = {}

    for emp, st, en in shifts:
        r = rate[emp]
        end_paid = en
        if en - st > break_after:
            end_paid = en - break_minutes
        for m in range(st, end_paid):
            day = m // 1440
            mod = m % 1440
            wk = day - day % 7
            key = (emp, wk)
            hol = day in holidays
            pct = 0
            if mod < 360 or mod >= 1320:
                pct = night_p
            if hol:
                if hol_p > pct:
                    pct = hol_p
            else:
                c = reg_count.get(key, 0)
                reg_count[key] = c + 1
                if c >= limit:
                    ot_min[key] = ot_min.get(key, 0) + 1
                    if ot_p > pct:
                        pct = ot_p
            paid[key] = paid.get(key, 0) + 1
            num[key] = num.get(key, 0) + r * (100 + pct)

    out = []
    for key in paid:
        emp, wk = key
        n = num[key]
        pay = (2 * n + 6000) // 12000
        out.append((date.fromordinal(wk).isoformat(), emp, paid[key],
                    ot_min.get(key, 0), pay))
    out.sort(key=lambda x: (x[0], x[1]))
    return [{"week": w, "employee": e, "paid_minutes": p,
             "overtime_minutes": o, "pay": pay} for w, e, p, o, pay in out]
