from datetime import datetime, timedelta, timezone, date


def _parse_utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def _parse_offset(s):
    sign = -1 if s[0] == "-" else 1
    hh, mm = s[1:].split(":")
    return sign * timedelta(hours=int(hh), minutes=int(mm))


def solve(data):
    site = data["site"]
    rules = data["rules"]
    offset = _parse_offset(site["utc_offset"])
    holidays = set(date.fromisoformat(h) for h in site["holidays"])

    break_after = rules["break_after"]
    break_minutes = rules["break_minutes"]
    weekly_limit = rules["weekly_limit"]
    night_pct = rules["night_percent"]
    ot_pct = rules["overtime_percent"]
    hol_pct = rules["holiday_percent"]

    rates = {e["id"]: e["rate"] for e in data["employees"]}

    # Per (week, employee): list of (utc_minute_datetime, kind info) for paid minutes.
    # We need chronological order of paid minutes within a week.
    # Gather per-employee per-week lists of paid minute records:
    # each record: (site_datetime_start_of_minute, is_holiday, is_night)
    # To keep it efficient, group consecutive minutes into segments.

    # Collect paid segments: (employee, site_start_naive, length_minutes)
    segments = []
    for sh in data["shifts"]:
        emp = sh["employee"]
        start = _parse_utc(sh["start"])
        end = _parse_utc(sh["end"])
        total = int((end - start).total_seconds() // 60)
        brk_start = total - break_minutes if total > break_after else total
        paid_len = brk_start
        if paid_len <= 0:
            continue
        site_start = (start + offset).replace(tzinfo=None)
        segments.append((emp, site_start, paid_len))

    def week_start(d):
        # Sunday-based week start
        days_since_sunday = (d.weekday() + 1) % 7
        return d - timedelta(days=days_since_sunday)

    # Expand into per-minute records grouped by (week, employee), but we can
    # process by splitting segments at day/night boundaries to keep it fast.
    # Simpler: iterate minute-by-minute; total paid minutes bounded by
    # 100 shifts * 1440 minutes = 144000, which is fine.
    per_week = {}  # (week_date, emp) -> list of minute infos in chronological order
    for emp, site_start, paid_len in segments:
        t = site_start
        for i in range(paid_len):
            cur = t + timedelta(minutes=i)
            d = cur.date()
            wk = week_start(d)
            is_hol = d in holidays
            hr = cur.hour
            is_night = hr >= 22 or hr < 6
            per_week.setdefault((wk, emp), []).append((cur, is_hol, is_night))

    results = []
    for (wk, emp), minutes in per_week.items():
        minutes.sort(key=lambda x: x[0])
        rate = rates[emp]
        paid_minutes = len(minutes)
        regular_count = 0  # counts non-holiday minutes consumed toward weekly_limit
        overtime_minutes = 0
        total_cents_x = 0  # pay in units of cents * 60 to keep exact rational
        for cur, is_hol, is_night in minutes:
            if is_hol:
                is_ot = False
            else:
                regular_count += 1
                is_ot = regular_count > weekly_limit
            if is_ot:
                overtime_minutes += 1
            pcts = []
            if is_night:
                pcts.append(night_pct)
            if is_ot:
                pcts.append(ot_pct)
            if is_hol:
                pcts.append(hol_pct)
            best = max(pcts) if pcts else 0
            # base per minute = rate/60 cents; multiply by (100+best)/100
            # exact numerator scaled by 60*100
            total_cents_x += rate * (100 + best)
        # total pay in cents = total_cents_x / (60*100); round half up
        denom = 6000
        q, r = divmod(total_cents_x, denom)
        if 2 * r >= denom:
            q += 1
        results.append({
            "week": wk.isoformat(),
            "employee": emp,
            "paid_minutes": paid_minutes,
            "overtime_minutes": overtime_minutes,
            "pay": q,
        })

    def emp_key(s):
        # digits before letters, shorter before longer with same prefix
        return s

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
