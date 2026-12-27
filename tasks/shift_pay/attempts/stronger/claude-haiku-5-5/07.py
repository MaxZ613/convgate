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

    # Per (week, employee): list of minute records in chronological order
    # Each record: (site_datetime_minute_start, paid_flag)
    # We accumulate per employee the sequence of paid minutes sorted by time.
    per_emp = {e["id"]: [] for e in data["employees"]}

    for sh in data["shifts"]:
        start = _parse_utc(sh["start"])
        end = _parse_utc(sh["end"])
        total = int((end - start).total_seconds() // 60)
        paid_len = total
        if total > break_after:
            paid_len = total - break_minutes
        # paid minutes are the first paid_len minutes of the shift
        # (break is the last break_minutes minutes)
        emp = sh["employee"]
        lst = per_emp[emp]
        for i in range(paid_len):
            t = start + timedelta(minutes=i)
            lst.append(t + offset)  # site-time naive-ish (aware) datetime

    results = []
    for emp_id, minutes in per_emp.items():
        if not minutes:
            continue
        minutes.sort()
        rate = rates[emp_id]

        # group by week
        weeks = {}
        for t in minutes:
            d = t.date()
            # Sunday-based week start: weekday() Monday=0..Sunday=6
            days_since_sunday = (d.weekday() + 1) % 7
            wstart = d - timedelta(days=days_since_sunday)
            weeks.setdefault(wstart, []).append(t)

        for wstart in sorted(weeks.keys()):
            wmins = weeks[wstart]  # chronological
            paid_minutes = len(wmins)
            # overtime determination: non-holiday minutes in order
            nonhol_index = 0
            ot_flags = []
            for t in wmins:
                if t.date() in holidays:
                    ot_flags.append(False)
                else:
                    ot_flags.append(nonhol_index >= weekly_limit)
                    nonhol_index += 1
            overtime_minutes = sum(1 for f in ot_flags if f)

            # pay in units of cents * 60 to stay exact: rate per minute = rate/60
            # minute value (scaled by 60): rate * (100 + pct) / 100 ... keep rational
            # Use numerator over denominator 60*100
            total_num = 0  # sum of rate * multiplier_percent (scaled by 100)
            for t, is_ot in zip(wmins, ot_flags):
                is_night = t.hour >= 22 or t.hour < 6
                is_hol = t.date() in holidays
                pct = 0
                if is_night:
                    pct = max(pct, night_pct)
                if is_ot:
                    pct = max(pct, ot_pct)
                if is_hol:
                    pct = max(pct, hol_pct)
                total_num += rate * (100 + pct)
            # pay_cents = total_num / (60 * 100), round half up
            denom = 6000
            pay = (2 * total_num + denom) // (2 * denom)

            results.append({
                "week": wstart.isoformat(),
                "employee": emp_id,
                "paid_minutes": paid_minutes,
                "overtime_minutes": overtime_minutes,
                "pay": pay,
            })

    def emp_key(s):
        # digits before letters: ASCII digits (48-57) < letters (97-122) already
        return s

    results.sort(key=lambda r: (r["week"], r["employee"]))
    return results
