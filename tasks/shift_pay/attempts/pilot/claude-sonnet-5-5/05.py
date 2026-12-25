from datetime import date

def solve(data):
    site = data["site"]
    off = site["utc_offset"]
    sign = -1 if off[0] == '-' else 1
    offset = sign * (int(off[1:3]) * 60 + int(off[4:6]))
    EPOCH = date(1970, 1, 1).toordinal()

    def day_num(s):
        y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
        return date(y, m, d).toordinal() - EPOCH

    holidays = set(day_num(h) for h in site["holidays"])

    def parse(ts):
        d = day_num(ts)
        hh = int(ts[11:13])
        mm = int(ts[14:16])
        return d * 1440 + hh * 60 + mm

    rules = data["rules"]
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    limit = rules["weekly_limit"]
    night_p = rules["night_percent"]
    ot_p = rules["overtime_percent"]
    hol_p = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}
    shifts = []
    for s in data["shifts"]:
        shifts.append((parse(s["start"]), parse(s["end"]), s["employee"]))
    shifts.sort()

    state = {}  # (week, emp) -> [paid, ot, num, regular_count]
    for st, en, emp in shifts:
        dur = en - st
        paid_end = en
        if dur > break_after:
            paid_end = en - break_minutes
        rate = rates[emp]
        for t in range(st, paid_end):
            local = t + offset
            d = local // 1440
            mod = local - d * 1440
            wstart = d - (d + 4) % 7
            key = (wstart, emp)
            rec = state.get(key)
            if rec is None:
                rec = [0, 0, 0, 0]
                state[key] = rec
            rec[0] += 1
            p = 0
            if d in holidays:
                p = hol_p
            else:
                if rec[3] >= limit:
                    rec[1] += 1
                    p = ot_p
                rec[3] += 1
            if mod >= 1320 or mod < 360:
                if night_p > p:
                    p = night_p
            rec[2] += rate * (100 + p)

    out = []
    for (w, emp), rec in state.items():
        if rec[0] <= 0:
            continue
        pay = (2 * rec[2] + 6000) // 12000
        wd = date.fromordinal(w + EPOCH).isoformat()
        out.append({"week": wd, "employee": emp, "paid_minutes": rec[0],
                    "overtime_minutes": rec[1], "pay": pay})
    out.sort(key=lambda r: (r["week"], r["employee"]))
    return out
