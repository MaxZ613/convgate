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

    # Collect paid minutes per (week, employee) in worked order.
    # Each paid minute: (utc_minute_datetime_local_naive, ...) -> we store local start.
    # Group shifts per employee sorted by time so overtime ordering is chronological.
    per_emp = {}
    for sh in data["shifts"]:
        per_emp.setdefault(sh["employee"], []).append(sh)

    # weeks[(week_sunday, emp)] = list of (local_minute_start, is_holiday, night, )
    weeks = {}

    for emp, shifts in per_emp.items():
        shifts_sorted = sorted(shifts, key=lambda s: _parse_utc(s["start"]))
        for sh in shifts_sorted:
            start = _parse_utc(sh["start"])
            end = _parse_utc(sh["end"])
            total = int((end - start).total_seconds() // 60)
            if total > break_after:
                paid_len = total - break_minutes
            else:
                paid_len = total
            # Walk paid minutes in local time.
            for i in range(paid_len):
                utc_min = start + timedelta(minutes=i)
                local = utc_min + offset
                local_naive = local.replace(tzinfo=None)
                d = local_naive.date()
                # Week start: Sunday. weekday(): Monday=0..Sunday=6
                days_since_sun = (d.weekday() + 1) % 7
                week_start = d - timedelta(days=days_since_sun)
                is_hol = d in holidays
                hour = local_naive.hour
                is_night = hour >= 22 or hour < 6
                key = (week_start, emp)
                weeks.setdefault(key, []).append((is_hol, is_night))

    results = []
    for (week_start, emp) in sorted(weeks.keys(), key=lambda k: (k[0], k[1])):
        minutes = weeks[(week_start, emp)]
        rate = rates[emp]
        paid_minutes = len(minutes)
        regular_used = 0
        overtime_minutes = 0
        # Numerator over 60*100 scaled: pay_units = rate * multiplier(pct) per minute
        # cents per minute = rate/60 * (100+pct)/100 => rate*(100+pct)/6000
        # Use integer accumulation: total = sum rate*(100+pct) ; pay = total/6000 rounded half up.
        total_num = 0
        for is_hol, is_night in minutes:
            if is_hol:
                is_ot = False
                pct_candidates = [hol_pct]
            else:
                if regular_used < weekly_limit:
                    regular_used += 1
                    is_ot = False
                else:
                    is_ot = True
                    overtime_minutes += 1
                pct_candidates = []
                if is_ot:
                    pct_candidates.append(ot_pct)
                if is_night:
                    pct_candidates.append(night_pct)
            pct = max([0] + pct_candidates) if pct_candidates else 0
            # Holiday minutes still get holiday pct; combine via max rule.
            if is_hol:
                pct = max(0, hol_pct)
            total_num += rate * (100 + pct)
        # pay = total_num / 6000 cents, rounded half up
        pay = (2 * total_num + 6000) // (2 * 6000)
        results.append({
            "week": week_start.isoformat(),
            "employee": emp,
            "paid_minutes": paid_minutes,
            "overtime_minutes": overtime_minutes,
            "pay": pay,
        })

    return results
