from datetime import datetime, timedelta, timezone, date


def _parse_utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def _parse_offset(s):
    sign = -1 if s[0] == "-" else 1
    hh, mm = s[1:].split(":")
    return sign * (int(hh) * 60 + int(mm))


def solve(data):
    site = data["site"]
    rules = data["rules"]
    off = _parse_offset(site["utc_offset"])
    holidays = set(date.fromisoformat(h) for h in site["holidays"])
    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    # Per (week, employee): list of paid minutes as (local_datetime, is_holiday, is_night)
    # Collect per employee all paid minutes in chronological order.
    per_emp = {eid: [] for eid in rates}

    for sh in data["shifts"]:
        eid = sh["employee"]
        start_utc = _parse_utc(sh["start"])
        end_utc = _parse_utc(sh["end"])
        total = int((end_utc - start_utc).total_seconds() // 60)
        if total > break_after:
            paid_len = total - break_minutes
        else:
            paid_len = total
        local_start = start_utc.replace(tzinfo=None) + timedelta(minutes=off)
        for i in range(paid_len):
            t = local_start + timedelta(minutes=i)
            per_emp[eid].append(t)

    def week_start(d):
        # Sunday on or before d
        days_since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=days_since_sunday)

    # Group per (week, emp)
    groups = {}
    for eid, minutes in per_emp.items():
        for t in minutes:
            wk = week_start(t.date())
            groups.setdefault((wk, eid), []).append(t)

    results = []
    for (wk, eid), minutes in groups.items():
        minutes.sort()
        paid = len(minutes)
        reg_used = 0
        ot_count = 0
        total_cents_num = 0  # exact value numerator scaled by 60 * 100 denominator
        # pay in cents = sum over minutes of rate/60 * (1 + pct/100) for highest pct
        # Use integer arithmetic: each minute contributes rate * (100 + pct) / (60 * 100)
        rate = rates[eid]
        acc = 0  # numerator over denominator 6000
        for t in minutes:
            is_hol = t.date() in holidays
            is_night = t.hour >= 22 or t.hour < 6
            if is_hol:
                is_ot = False
            else:
                reg_used += 1
                is_ot = reg_used > weekly_limit
            if is_ot:
                ot_count += 1
            pcts = []
            if is_night:
                pcts.append(night_pct)
            if is_ot:
                pcts.append(ot_pct)
            if is_hol:
                pcts.append(hol_pct)
            pct = max(pcts) if pcts else 0
            acc += rate * (100 + pct)
        # pay_cents = acc / (60*100)
        denom = 6000
        q, r = divmod(acc, denom)
        if 2 * r >= denom:
            q += 1
        results.append({
            "week": wk.isoformat(),
            "employee": eid,
            "paid_minutes": paid,
            "overtime_minutes": ot_count,
            "pay": q,
        })

    def emp_key(s):
        # digits before letters; shorter before longer prefix — plain string compare
        # satisfies this for chars '0'-'9' < 'a'-'z' in ASCII.
        return s

    results.sort(key=lambda r: (r["week"], emp_key(r["employee"])))
    return results
