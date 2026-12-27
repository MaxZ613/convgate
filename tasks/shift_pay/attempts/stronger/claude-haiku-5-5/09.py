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
    ids = [e["id"] for e in data["employees"]]

    # Per (week, employee): list of (site_minute_datetime_naive) paid minutes with extra info
    # We accumulate minute records: key (week_start_date, emp) -> list of (site_dt, ...)
    # To keep it efficient, we process per shift producing paid minute start times in site time.
    # Then group per employee-week, sort by time, apply overtime.

    per_emp_week = {}  # (emp, week) -> list of (site_naive_dt)

    for sh in data["shifts"]:
        emp = sh["employee"]
        start_utc = _parse_utc(sh["start"])
        end_utc = _parse_utc(sh["end"])
        total = int((end_utc - start_utc).total_seconds() // 60)
        paid = total - break_minutes if total > break_after else total
        if paid <= 0:
            continue
        s_site = start_utc.replace(tzinfo=None) + timedelta(minutes=off)
        for i in range(paid):
            t = s_site + timedelta(minutes=i)
            d = t.date()
            # Sunday-based week start: weekday() Monday=0..Sunday=6
            days_since_sunday = (d.weekday() + 1) % 7
            wk = d - timedelta(days=days_since_sunday)
            per_emp_week.setdefault((emp, wk), []).append(t)

    results = []
    for (emp, wk), times in per_emp_week.items():
        times.sort()
        rate = rates[emp]
        paid_minutes = len(times)
        ot_count = 0
        regular_seen = 0
        total_cents = 0.0
        # Use exact arithmetic: pay = sum(rate/60 * (1 + pct/100)) per minute
        # Use integer scaling: amount per minute in units of 1/(60*100) cents = rate * (100 + pct)
        # total_scaled = sum(rate * (100 + p)) over minutes; cents = total_scaled / (60*100)
        total_scaled = 0
        for t in times:
            d = t.date()
            is_hol = d in holidays
            if is_hol:
                is_ot = False
            else:
                regular_seen += 1
                is_ot = regular_seen > weekly_limit
            if is_ot:
                ot_count += 1
            is_night = t.hour >= 22 or t.hour < 6
            cands = [0]
            if is_night:
                cands.append(night_pct)
            if is_ot:
                cands.append(ot_pct)
            if is_hol:
                cands.append(hol_pct)
            p = max(cands)
            total_scaled += rate * (100 + p)
        denom = 6000
        # round half up: floor((2*num + denom) / (2*denom))
        pay = (2 * total_scaled + denom) // (2 * denom)
        results.append({
            "week": wk.isoformat(),
            "employee": emp,
            "paid_minutes": paid_minutes,
            "overtime_minutes": ot_count,
            "pay": pay,
        })

    def emp_key(s):
        # digits before letters: ASCII digits (48-57) < letters (97-122), default str compare works
        return s

    results.sort(key=lambda r: (r["week"], emp_key(r["employee"])))
    return results
